"""One separation job = one process.

Reads an audio file, runs the vendored (patched) DeFormer, writes 12 PCM16 WAV stems
plus an instrumental (all stems except vocals) and reports JSON-lines events on stdout.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
import traceback
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
if not getattr(sys, "frozen", False):
    # In a PyInstaller build the vendored package is bundled as a regular module.
    sys.path.insert(0, str(APP_DIR / "vendor" / "deformer"))

import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402
import torch  # noqa: E402

SOURCES = ("drums", "bass", "vocals", "piano", "ac_guitar", "e_guitar",
           "wind", "pitched_perc", "keys", "sitar", "sfx", "strings")
PEAK_BINS = 96
EVENTS_PATH: str | None = None


def emit(**event) -> None:
    line = json.dumps(event, ensure_ascii=False)
    if EVENTS_PATH:
        try:
            with open(EVENTS_PATH, "a", encoding="utf-8") as f:
                f.write(line + "\n")
        except OSError:
            pass
    try:
        print(line, flush=True)
    except Exception:  # noqa: BLE001 - a windowed frozen exe has no console
        pass


def peaks_of(sig: torch.Tensor) -> list[float]:
    """96-bin normalised amplitude envelope of [C, N] (max over channels and bin time)."""
    a = sig.detach().abs().amax(dim=0).float().numpy().astype(np.float64)
    n = len(a)
    if n == 0:
        return [0.0] * PEAK_BINS
    edges = np.linspace(0, n, PEAK_BINS + 1).astype(np.int64)
    peaks = []
    for s, e in zip(edges[:-1], edges[1:]):
        peaks.append(float(a[s:e].max()) if e > s else 0.0)
    top = max(peaks) or 1.0
    return [round(p / top, 3) for p in peaks]


def rms_of(sig: torch.Tensor) -> float:
    return float(sig.detach().float().pow(2).mean().sqrt())


def write_stem(path: Path, sig: torch.Tensor, sr: int) -> None:
    arr = sig.detach().float().cpu().numpy().T
    sf.write(str(path), np.clip(arr, -1.0, 1.0), int(sr), subtype="PCM_16")


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--model", required=True)
    p.add_argument("--input", required=True)
    p.add_argument("--outdir", required=True)
    p.add_argument("--device", default="auto")
    p.add_argument("--overlap", type=float, default=0.5)
    p.add_argument("--attn-chunk", type=int, default=32)
    p.add_argument("--mlp-chunk", type=int, default=32768)
    p.add_argument("--slot-chunk", type=int, default=4)
    p.add_argument("--stems", default=None,
                   help="comma-separated outputs to write (default: all 12 stems + instrumental)")
    p.add_argument("--events", default=None, help=argparse.SUPPRESS)
    args = p.parse_args()
    global EVENTS_PATH
    EVENTS_PATH = args.events

    t0 = time.time()
    job = {"model": Path(args.model).name}
    try:
        from deformer import Separator, load_model, read_audio

        requested = set((args.stems or "").split(",")) if args.stems else set(SOURCES) | {"instrumental"}
        requested = {x.strip() for x in requested if x.strip() in set(SOURCES) | {"instrumental"}}
        write_sources = [name for name in SOURCES if name in requested]
        want_inst = "instrumental" in requested
        if not write_sources and not want_inst:
            raise ValueError("Не выбрано ни одного стэма")

        emit(type="progress", stage="loading_model", progress=0.0)
        if args.device == "auto":
            device = "cuda" if torch.cuda.is_available() else "cpu"
        else:
            device = args.device
        if device == "cuda" and not torch.cuda.is_available():
            emit(type="warning", message="CUDA is not available, using CPU")
            device = "cpu"
        gpu_name = torch.cuda.get_device_name(0) if device == "cuda" else None
        vram_gb = (torch.cuda.get_device_properties(0).total_memory / 2**30) if device == "cuda" else 0.0
        emit(type="info", device=device, gpu_name=gpu_name, vram_gb=round(vram_gb, 1))

        model = load_model(args.model, device=device)
        sep = Separator(model, overlap=args.overlap, batch_size=1,
                        attn_chunk=args.attn_chunk or None,
                        mlp_chunk=args.mlp_chunk or None,
                        slot_chunk=args.slot_chunk or None)
        emit(type="progress", stage="reading", progress=0.01)

        wav, sr = read_audio(args.input)
        duration = float(wav.shape[-1]) / float(sr)
        emit(type="progress", stage="reading", progress=0.02, duration=duration, sr=int(sr),
             channels=int(wav.shape[0]))
        total_windows = {"n": 1}

        def on_progress(done: int, total: int) -> None:
            total_windows["n"] = total
            frac = done / max(1, total)
            emit(type="progress", stage="separating", progress=0.02 + 0.88 * frac,
                 windows_done=done, windows_total=total)

        out = sep.separate(wav, sr, progress=on_progress)
        if device == "cuda":
            torch.cuda.empty_cache()

        outdir = Path(args.outdir)
        outdir.mkdir(parents=True, exist_ok=True)

        stems_meta = []
        total_writes = len(write_sources) + (1 if want_inst else 0)
        for idx, name in enumerate(write_sources):
            sig = out[name]
            emit(type="progress", stage="writing", progress=0.90 + 0.08 * idx / total_writes)
            path = outdir / f"{name}.wav"
            write_stem(path, sig, sr)
            stems_meta.append({"name": name, "file": path.name, "rms": round(rms_of(sig), 6),
                               "peaks": peaks_of(sig)})

        inst_meta = None
        if want_inst:
            # Instrumental = sum of all stems except the lead vocal (the mixture is additive in DeMix).
            # It is always built from all 11 non-vocal stems, regardless of which stems are selected for export.
            inst = None
            for name in SOURCES:
                if name == "vocals":
                    continue
                part = out[name]
                inst = part.clone() if inst is None else inst.add_(part)
            emit(type="progress", stage="writing",
                 progress=0.90 + 0.08 * len(write_sources) / total_writes)
            inst_path = outdir / "instrumental.wav"
            write_stem(inst_path, inst, sr)
            inst_meta = {"name": "instrumental", "file": inst_path.name, "rms": round(rms_of(inst), 6),
                         "peaks": peaks_of(inst)}

        meta = {
            "source_file": Path(args.input).name,
            "model": Path(args.model).name,
            "device": device,
            "gpu_name": gpu_name,
            "duration": duration,
            "sample_rate": int(sr),
            "channels": int(wav.shape[0]),
            "windows": int(total_windows["n"]),
            "elapsed": round(time.time() - t0, 2),
            "stems": stems_meta,
            "instrumental": inst_meta,
        }
        (outdir / "deformer-studio.json").write_text(
            json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
        emit(type="done", elapsed=round(time.time() - t0, 2), duration=duration, sr=int(sr),
             channels=int(wav.shape[0]), stems=stems_meta, instrumental=inst_meta,
             model=meta["model"], device=device, gpu_name=gpu_name,
             windows=int(total_windows["n"]))
        return 0
    except Exception as exc:  # noqa: BLE001
        traceback.print_exc(file=sys.stderr)
        emit(type="error", message=str(exc) or exc.__class__.__name__,
             traceback=traceback.format_exc()[-4000:])
        return 1


if __name__ == "__main__":
    sys.exit(main())
