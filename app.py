"""DeFormer Studio — local 12-stem separator with a small web UI.

Pure stdlib HTTP server; the GPU work happens in `engine_worker.py` subprocesses so a
crash/OOM in inference cannot take the UI down. No data leaves this machine.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import mimetypes
import os
import queue
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import traceback
import urllib.parse
import urllib.request
import uuid
import webbrowser
import zipfile
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

APP_DIR = Path(__file__).resolve().parent
FROZEN = bool(getattr(sys, "frozen", False))
# In a PyInstaller onefile build code/assets live in the temporary _MEIPASS dir, while
# user data (models, uploads, results, state) must live next to the exe so it survives.
RESOURCE_DIR = Path(getattr(sys, "_MEIPASS", APP_DIR))
RUNTIME_DIR = Path(sys.executable).resolve().parent if FROZEN else APP_DIR
STATIC_DIR = RESOURCE_DIR / "static"
DATA_DIR = Path(os.environ.get("DEFORMER_STUDIO_DATA", str(RUNTIME_DIR / "data")))
RESULT_ROOT = Path(os.environ.get("DEFORMER_STUDIO_OUTPUT", str(DATA_DIR / "results")))
UPLOAD_DIR = DATA_DIR / "uploads"
LOG_DIR = DATA_DIR / "logs"
ZIP_DIR = DATA_DIR / "cache"
STATE_FILE = DATA_DIR / "state.json"
MODEL_DIR = Path(os.environ.get("DEFORMER_STUDIO_MODELS", str(RUNTIME_DIR / "models")))
VERSION = "0.4.0"

MODELS = {
    "s": {
        "id": "s", "name": "DeFormer-S", "file": "deformer_s.pt", "params": "46M",
        "size_bytes": 184163829,
        "sha256": "b29e871046261030f0d8a589d7d5f6db57b5779897cd9c0c4ede0c9f18dd2718",
        "vram": "≈ 4.6 ГБ", "note": "Быстрая, для 12 ГБ GPU",
    },
    "m": {
        "id": "m", "name": "DeFormer-M", "file": "deformer_m.pt", "params": "152.5M",
        "size_bytes": 610106807,
        "sha256": "71e7349625f591af13ecfb2a6dee3411f80609be7066bb278826ef0952d6f7ae",
        "vram": "≈ 7.4 ГБ", "note": "Качество выше, памяти больше",
    },
}
SOURCES = ("drums", "bass", "vocals", "piano", "ac_guitar", "e_guitar",
           "wind", "pitched_perc", "keys", "sitar", "sfx", "strings")
OUTPUT_CHOICES = SOURCES + ("instrumental",)
DEFAULT_OUTPUTS = list(OUTPUT_CHOICES)
ALLOWED_EXT = {".wav", ".flac", ".mp3", ".ogg", ".aiff", ".aif", ".opus"}
# Evaluation chunk sizes. Larger chunks = fewer kernel launches = faster, but more VRAM.
PERF_PRESETS = {
    "eco": {"attn_chunk": 32, "mlp_chunk": 32768, "slot_chunk": 4},
    "fast": {"attn_chunk": 64, "mlp_chunk": 65536, "slot_chunk": 6},
}

LOCK = threading.RLock()
JOB_QUEUE: "queue.Queue[str]" = queue.Queue()
RUNNING: dict = {"id": None, "proc": None, "cancelled": False}
DOWNLOADS: dict[str, dict] = {}
STATE: dict = {"selected_model": "s", "performance": "eco", "outputs": list(DEFAULT_OUTPUTS), "tracks": []}
SERVER_INFO: dict = {"url": "", "device": os.environ.get("DEFORMER_DEVICE", "auto")}
SHUTTING_DOWN = threading.Event()


def log(*args) -> None:
    try:
        print("[deformer-studio]", *args, flush=True)
    except Exception:  # noqa: BLE001 - windowed exe has no console (stdout is None)
        pass


def ensure_dirs() -> None:
    for d in (DATA_DIR, RESULT_ROOT, UPLOAD_DIR, LOG_DIR, ZIP_DIR, MODEL_DIR):
        d.mkdir(parents=True, exist_ok=True)


def query_gpu() -> dict:
    try:
        out = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=6,
        )
        line = out.stdout.strip().splitlines()[0]
        name, mb = [x.strip() for x in line.split(",")[:2]]
        return {"name": name, "vram_gb": round(int(float(mb)) / 1024, 1)}
    except Exception:  # noqa: BLE001
        return None


GPU_INFO = query_gpu()


def find_track(track_id: str) -> dict | None:
    for t in STATE["tracks"]:
        if t["id"] == track_id:
            return t
    return None


def public_track(t: dict) -> dict:
    tid = t["id"]

    def stem_public(s: dict) -> dict:
        return {
            "name": s["name"],
            "url": f"/api/tracks/{tid}/stems/{s['name']}",
            "peaks": s.get("peaks", []),
            "rms": s.get("rms", 0.0),
        }

    return {
        "id": tid, "name": t["name"], "size": t.get("size", 0),
        "duration": t.get("duration"), "sr": t.get("sr"), "channels": t.get("channels"),
        "status": t.get("status", "ready"), "progress": t.get("progress", 0.0),
        "stage": t.get("stage", ""), "error": t.get("error"),
        "model_used": t.get("model_used"), "elapsed": t.get("elapsed"),
        "created_at": t.get("created_at", 0),
        "stems": [stem_public(s) for s in t.get("stems", [])],
        "instrumental": stem_public(t["instrumental"]) if t.get("instrumental") else None,
        "download_zip": f"/api/tracks/{tid}/download.zip",
    }


def public_state() -> dict:
    with LOCK:
        models = []
        for mid, spec in MODELS.items():
            path = MODEL_DIR / spec["file"]
            ok = path.exists() and path.stat().st_size >= int(spec["size_bytes"] * 0.98)
            dl = DOWNLOADS.get(mid)
            models.append({
                "id": mid, "name": spec["name"], "params": spec["params"],
                "size_mb": round(spec["size_bytes"] / 1024 / 1024, 1),
                "vram": spec["vram"], "note": spec["note"], "available": ok,
                "download": dl if dl and dl.get("status") != "done" else None,
            })
        tracks = [public_track(t) for t in STATE["tracks"]]
        selected = STATE.get("selected_model", "s")
        running = RUNNING.get("id")
        queued = sum(1 for t in STATE["tracks"] if t.get("status") == "queued")
        return {
            "version": VERSION,
            "app": {
                "name": "DeFormer Studio", "version": VERSION,
                "gpu": GPU_INFO, "device": SERVER_INFO["device"],
                "results_dir": str(RESULT_ROOT),
            },
            "models": models,
            "selected_model": selected,
            "performance": STATE.get("performance", "eco"),
            "performance_presets": list(PERF_PRESETS.keys()),
            "outputs": list(STATE.get("outputs", DEFAULT_OUTPUTS)),
            "output_choices": list(OUTPUT_CHOICES),
            "tracks": tracks,
            "queue": {"running": running, "queued": queued},
        }


def persist_state() -> None:
    with LOCK:
        data = {"version": 1, "selected_model": STATE.get("selected_model", "s"),
                "performance": STATE.get("performance", "eco"),
                "outputs": list(STATE.get("outputs", DEFAULT_OUTPUTS)),
                "tracks": STATE["tracks"]}
        try:
            tmp = STATE_FILE.with_suffix(".tmp")
            tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            os.replace(tmp, STATE_FILE)
        except Exception as exc:  # noqa: BLE001
            log("persist failed:", exc)


def load_state() -> None:
    if not STATE_FILE.exists():
        return
    try:
        data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        STATE["selected_model"] = data.get("selected_model", "s")
        perf = data.get("performance", "eco")
        STATE["performance"] = perf if perf in PERF_PRESETS else "eco"
        raw_outputs = data.get("outputs")
        if isinstance(raw_outputs, list):
            chosen = set(x for x in raw_outputs if isinstance(x, str) and x in OUTPUT_CHOICES)
            STATE["outputs"] = [x for x in OUTPUT_CHOICES if x in chosen] or list(DEFAULT_OUTPUTS)
        else:
            STATE["outputs"] = list(DEFAULT_OUTPUTS)
        tracks = data.get("tracks", [])
        for t in tracks:
            if t.get("status") in ("queued", "running"):
                t["status"] = "failed"
                t["stage"] = "failed"
                t["error"] = "Разделение было прервано закрытием приложения"
            # a finished result whose files vanished is no longer usable
            if t.get("status") == "done" and t.get("output_dir"):
                missing = False
                for s in t.get("stems", []):
                    if not (Path(t["output_dir"]) / f"{s['name']}.wav").exists():
                        missing = True
                if t.get("instrumental") and not (Path(t["output_dir"]) / "instrumental.wav").exists():
                    missing = True
                if missing:
                    t["status"] = "failed"
                    t["error"] = "Файлы результата не найдены — запустите разделение ещё раз"
        STATE["tracks"] = tracks
    except Exception as exc:  # noqa: BLE001
        log("state load failed:", exc)


def safe_slug(name: str, max_len: int = 48) -> str:
    name = Path(str(name)).stem.strip()
    name = re.sub(r"[^\w.\-]+", "_", name, flags=re.UNICODE).strip("._")
    return (name or "track")[:max_len]


def normalize_outputs(raw) -> list[str] | None:
    """Validated, canonical-ordered selection of output names (None if empty/invalid)."""
    if not isinstance(raw, (list, tuple)):
        return None
    chosen = set(x for x in raw if isinstance(x, str) and x in OUTPUT_CHOICES)
    ordered = [x for x in OUTPUT_CHOICES if x in chosen]
    return ordered or None


# --------------------------------------------------------------------------- queue / worker

def kill_proc(proc: subprocess.Popen | None) -> None:
    if proc is None or proc.poll() is not None:
        return
    try:
        proc.kill()
    except Exception:  # noqa: BLE001
        pass
    try:
        proc.wait(timeout=5)
    except Exception:  # noqa: BLE001
        pass


def enqueue(ids: list[str] | None) -> list[str]:
    added = []
    with LOCK:
        for t in STATE["tracks"]:
            if ids is not None and t["id"] not in ids:
                continue
            if ids is None and t.get("status") not in ("ready", "failed", "cancelled"):
                continue
            if t.get("status") in ("queued", "running"):
                continue
            t["status"] = "queued"
            t["progress"] = 0.0
            t["stage"] = "queued"
            t["error"] = None
            added.append(t["id"])
            JOB_QUEUE.put(t["id"])
        if added:
            persist_state()
    return added


def cancel_track(track_id: str) -> bool:
    proc_to_kill = None
    with LOCK:
        t = find_track(track_id)
        if not t:
            return False
        if t.get("status") == "queued":
            t["status"] = "cancelled"
            t["stage"] = "cancelled"
            t["progress"] = 0.0
            persist_state()
            return True
        if t.get("status") == "running" and RUNNING.get("id") == track_id:
            t["status"] = "cancelled"
            t["stage"] = "cancelled"
            t["error"] = None
            RUNNING["cancelled"] = True
            proc_to_kill = RUNNING.get("proc")
            persist_state()
        else:
            return False
    kill_proc(proc_to_kill)
    return True


def stop_all() -> None:
    proc_to_kill = None
    with LOCK:
        for t in STATE["tracks"]:
            if t.get("status") == "queued":
                t["status"] = "cancelled"
                t["stage"] = "cancelled"
                t["progress"] = 0.0
        if RUNNING.get("id"):
            t = find_track(RUNNING["id"])
            if t and t.get("status") == "running":
                t["status"] = "cancelled"
                t["stage"] = "cancelled"
                t["error"] = None
            RUNNING["cancelled"] = True
            proc_to_kill = RUNNING.get("proc")
        persist_state()
    kill_proc(proc_to_kill)


def _update_progress(track_id: str, ev: dict) -> None:
    with LOCK:
        if RUNNING.get("id") != track_id:
            return
        t = find_track(track_id)
        if not t or t.get("status") != "running":
            return
        try:
            t["progress"] = round(max(0.0, min(1.0, float(ev.get("progress", t.get("progress", 0.0))))), 4)
        except Exception:  # noqa: BLE001
            pass
        t["stage"] = str(ev.get("stage", t.get("stage", "")))
        if ev.get("duration"):
            t["duration"] = float(ev["duration"])
        if ev.get("sr"):
            t["sr"] = int(ev["sr"])
        if ev.get("channels"):
            t["channels"] = int(ev["channels"])
        persist_state()


def dispatcher_loop() -> None:
    while not SHUTTING_DOWN.is_set():
        try:
            tid = JOB_QUEUE.get(timeout=0.5)
        except queue.Empty:
            continue
        proc: subprocess.Popen | None = None
        log_path = LOG_DIR / f"job_{tid}.log"
        try:
            with LOCK:
                t = find_track(tid)
                if not t or t.get("status") != "queued":
                    continue
                model_id = STATE.get("selected_model", "s")
                spec = MODELS.get(model_id, MODELS["s"])
                perf = PERF_PRESETS.get(STATE.get("performance", "eco"), PERF_PRESETS["eco"])
                outputs = list(STATE.get("outputs", DEFAULT_OUTPUTS))
                model_path = MODEL_DIR / spec["file"]
                if not model_path.exists() or model_path.stat().st_size < int(spec["size_bytes"] * 0.98):
                    t["status"] = "failed"
                    t["stage"] = "failed"
                    t["error"] = f"Модель {spec['name']} не скачана — нажмите «Скачать» в блоке модели слева"
                    persist_state()
                    continue
                outdir = RESULT_ROOT / f"{tid}_{safe_slug(t['name'])}"
                t["status"] = "running"
                t["progress"] = 0.0
                t["stage"] = "loading_model"
                t["error"] = None
                t["elapsed"] = None
                t["stems"] = []
                t["instrumental"] = None
                t["output_dir"] = str(outdir)
                t["model_used"] = spec["name"]
                t["started_at"] = time.time()
                RUNNING.update({"id": tid, "proc": None, "cancelled": False})
                logs_old = Path(t.get("path", ""))
                input_path = t.get("path", "")
                persist_state()
            if not input_path or not Path(input_path).exists():
                raise FileNotFoundError("Исходный аудиофайл не найден")
            shutil.rmtree(outdir, ignore_errors=True)
            outdir.mkdir(parents=True, exist_ok=True)

            if FROZEN:
                worker_cmd = [sys.executable, "--engine-worker"]
            else:
                worker_cmd = [sys.executable, "-u", str(APP_DIR / "engine_worker.py")]
            events_path = LOG_DIR / f"job_{tid}.events.jsonl"
            try:
                events_path.unlink()
            except OSError:
                pass
            cmd = worker_cmd + [
                "--model", str(model_path), "--input", str(input_path),
                "--outdir", str(outdir), "--device", SERVER_INFO["device"],
                "--overlap", "0.5",
                "--attn-chunk", str(perf["attn_chunk"]),
                "--mlp-chunk", str(perf["mlp_chunk"]),
                "--slot-chunk", str(perf["slot_chunk"]),
                "--stems", ",".join(outputs),
                "--events", str(events_path),
            ]
            env = os.environ.copy()
            env["PYTHONUNBUFFERED"] = "1"
            env["PYTHONIOENCODING"] = "utf-8"
            done_payload = None
            error_msg = None

            def handle_event_line(raw: bytes) -> None:
                nonlocal done_payload, error_msg
                raw = raw.strip()
                if not raw:
                    return
                try:
                    ev = json.loads(raw.decode("utf-8", "replace"))
                except Exception:  # noqa: BLE001
                    return
                et = ev.get("type")
                if et == "progress":
                    _update_progress(tid, ev)
                elif et == "done":
                    done_payload = ev
                elif et == "error":
                    error_msg = ev.get("message") or "Ошибка разделения"

            with open(log_path, "wb") as logf:
                # Events go through a file, not stdout: a windowed (console=False) PyInstaller
                # exe has no stdout, and this works for both dev and frozen builds.
                proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=logf, env=env,
                                        cwd=str(RUNTIME_DIR))
                with LOCK:
                    RUNNING["proc"] = proc
                pos = 0
                pending = b""
                while True:
                    if events_path.exists():
                        try:
                            with open(events_path, "rb") as ef:
                                ef.seek(pos)
                                chunk = ef.read()
                                pos = ef.tell()
                        except OSError:
                            chunk = b""
                        if chunk:
                            pending += chunk
                            while b"\n" in pending:
                                raw, pending = pending.split(b"\n", 1)
                                handle_event_line(raw)
                    if proc.poll() is not None:
                        # final drain after the process exited
                        time.sleep(0.05)
                        try:
                            with open(events_path, "rb") as ef:
                                ef.seek(pos)
                                pending += ef.read()
                        except OSError:
                            pass
                        for raw in pending.split(b"\n"):
                            handle_event_line(raw)
                        break
                    time.sleep(0.12)
                rc = proc.wait()

            with LOCK:
                t = find_track(tid)
                if t is None:
                    pass
                elif t.get("status") == "cancelled":
                    t["progress"] = 0.0
                elif done_payload is not None and rc == 0:
                    t["status"] = "done"
                    t["progress"] = 1.0
                    t["stage"] = "done"
                    t["error"] = None
                    t["duration"] = done_payload.get("duration", t.get("duration"))
                    t["sr"] = done_payload.get("sr", t.get("sr"))
                    t["channels"] = done_payload.get("channels", t.get("channels"))
                    t["elapsed"] = done_payload.get("elapsed")
                    t["model_used"] = done_payload.get("model") or MODELS[model_id]["file"]
                    t["stems"] = done_payload.get("stems", [])
                    t["instrumental"] = done_payload.get("instrumental")
                    t["windows"] = done_payload.get("windows")
                else:
                    if not error_msg:
                        error_msg = f"Процесс разделения завершился с кодом {rc}"
                        try:
                            tail = log_path.read_text(encoding="utf-8", errors="replace").strip().splitlines()[-8:]
                            if tail:
                                error_msg += "\n" + "\n".join(tail)
                        except Exception:  # noqa: BLE001
                            pass
                    t["status"] = "failed"
                    t["stage"] = "failed"
                    t["error"] = error_msg
                RUNNING.update({"id": None, "proc": None, "cancelled": False})
                persist_state()
        except Exception as exc:  # noqa: BLE001
            log("dispatcher error:", traceback.format_exc())
            with LOCK:
                t = find_track(tid)
                if t and t.get("status") not in ("cancelled", "done"):
                    t["status"] = "failed"
                    t["stage"] = "failed"
                    t["error"] = str(exc)
                RUNNING.update({"id": None, "proc": None, "cancelled": False})
                persist_state()
            kill_proc(proc)


# --------------------------------------------------------------------------- model download

def start_model_download(model_id: str) -> tuple[bool, str]:
    spec = MODELS.get(model_id)
    if spec is None:
        return False, "unknown model"
    dest = MODEL_DIR / spec["file"]
    if dest.exists() and dest.stat().st_size >= int(spec["size_bytes"] * 0.98):
        return True, "already available"
    with LOCK:
        dl = DOWNLOADS.get(model_id)
        if dl and dl.get("status") == "downloading":
            return True, "downloading"
        DOWNLOADS[model_id] = {"status": "downloading", "progress": 0.0, "error": None}

    def work() -> None:
        tmp = dest.with_suffix(dest.suffix + ".part")
        try:
            url = f"https://huggingface.co/facebook/DeFormer/resolve/main/{spec['file']}"
            req = urllib.request.Request(url, headers={"User-Agent": f"DeFormerStudio/{VERSION}"})
            hasher = hashlib.sha256()
            done = 0
            with urllib.request.urlopen(req, timeout=120) as resp, open(tmp, "wb") as f:
                total = int(resp.headers.get("Content-Length") or spec["size_bytes"])
                while True:
                    chunk = resp.read(1024 * 1024)
                    if not chunk:
                        break
                    f.write(chunk)
                    hasher.update(chunk)
                    done += len(chunk)
                    with LOCK:
                        DOWNLOADS[model_id]["progress"] = round(min(0.99, done / max(1, total)), 4)
            if hasher.hexdigest().lower() != spec["sha256"].lower():
                raise RuntimeError("SHA-256 скачанного файла не совпал с официальным checksums.sha256")
            os.replace(tmp, dest)
            with LOCK:
                DOWNLOADS[model_id] = {"status": "done", "progress": 1.0, "error": None}
            log("model downloaded:", spec["name"])
        except Exception as exc:  # noqa: BLE001
            try:
                tmp.unlink(missing_ok=True)
            except Exception:  # noqa: BLE001
                pass
            with LOCK:
                DOWNLOADS[model_id] = {"status": "error", "progress": 0.0, "error": str(exc)}
            log("model download failed:", exc)

    threading.Thread(target=work, daemon=True, name=f"download-{model_id}").start()
    return True, "started"


# --------------------------------------------------------------------------- file serving

def guess_type(path: Path) -> str:
    ext = path.suffix.lower()
    return {
        ".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
        ".js": "application/javascript; charset=utf-8", ".json": "application/json; charset=utf-8",
        ".svg": "image/svg+xml", ".png": "image/png", ".ico": "image/x-icon",
        ".wav": "audio/wav", ".flac": "audio/flac", ".mp3": "audio/mpeg",
    }.get(ext) or mimetypes.guess_type(str(path))[0] or "application/octet-stream"


def parse_range(header: str | None, size: int):
    if not header or not header.startswith("bytes="):
        return None
    spec = header[6:].split(",")[0].strip()
    if "-" not in spec:
        return "invalid"
    a, b = spec.split("-", 1)
    try:
        if a == "":
            length = int(b)
            start = max(0, size - length)
            end = size - 1
        else:
            start = int(a)
            end = int(b) if b else size - 1
    except ValueError:
        return "invalid"
    if start < 0 or start >= size or end < start:
        return "invalid"
    return start, min(end, size - 1)


class AppHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = f"DeFormerStudio/{VERSION}"

    def log_message(self, fmt: str, *args) -> None:  # silence polling noise
        if "/api/state" in (fmt % args):
            return
        log(fmt % args)

    # ---- helpers
    def send_json(self, obj, status: int = 200) -> None:
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def send_error_json(self, status: int, message: str) -> None:
        self.send_json({"error": message}, status)

    def read_json_body(self) -> dict:
        try:
            length = int(self.headers.get("Content-Length") or "0")
            if length <= 0:
                return {}
            raw = self.rfile.read(length)
            return json.loads(raw.decode("utf-8") or "{}")
        except Exception:  # noqa: BLE001
            return {}

    def serve_file(self, path: Path, download_name: str | None = None) -> None:
        if not path.is_file():
            self.send_error_json(404, "file not found")
            return
        size = path.stat().st_size
        rng = parse_range(self.headers.get("Range"), size)
        if rng == "invalid":
            self.send_response(416)
            self.send_header("Content-Range", f"bytes */{size}")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if rng is None:
            start, end = 0, size - 1
            self.send_response(200)
        else:
            start, end = rng
            self.send_response(206)
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.send_header("Content-Type", guess_type(path))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(end - start + 1))
        self.send_header("Cache-Control", "no-store")
        if download_name:
            quoted = urllib.parse.quote(download_name)
            self.send_header("Content-Disposition", f"attachment; filename*=UTF-8''{quoted}")
        self.end_headers()
        try:
            with open(path, "rb") as f:
                f.seek(start)
                left = end - start + 1
                while left > 0:
                    chunk = f.read(min(1024 * 256, left))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    left -= len(chunk)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def serve_static(self, rel: str) -> None:
        rel = rel.lstrip("/")
        if rel == "":
            rel = "index.html"
        candidate = (STATIC_DIR / rel).resolve()
        try:
            candidate.relative_to(STATIC_DIR.resolve())
        except ValueError:
            self.send_error_json(404, "not found")
            return
        if not candidate.is_file():
            self.send_error_json(404, "not found")
            return
        self.serve_file(candidate)

    # ---- GET
    def do_GET(self) -> None:  # noqa: N802
        parts = urllib.parse.urlsplit(self.path)
        path = urllib.parse.unquote(parts.path)
        try:
            if path == "/api/state":
                self.send_json(public_state())
                return
            m = re.fullmatch(r"/api/tracks/([0-9a-f]+)/(audio|stems/([a-z_]+)|download\.zip)", path)
            if m:
                tid, kind, stem_name = m.group(1), m.group(2), m.group(3)
                with LOCK:
                    t = find_track(tid)
                if not t:
                    self.send_error_json(404, "track not found")
                    return
                if kind == "audio":
                    self.serve_file(Path(t["path"]))
                elif kind.startswith("stems/"):
                    if stem_name not in SOURCES and stem_name != "instrumental":
                        self.send_error_json(404, "unknown stem")
                        return
                    if not t.get("output_dir") or t.get("status") != "done":
                        self.send_error_json(404, "stems are not ready")
                        return
                    self.serve_file(Path(t["output_dir"]) / f"{stem_name}.wav",
                                    download_name=f"{safe_slug(t['name'])}_{stem_name}.wav")
                elif kind == "download.zip":
                    if t.get("status") != "done" or not t.get("output_dir"):
                        self.send_error_json(404, "stems are not ready")
                        return
                    zpath = build_zip(t)
                    self.serve_file(zpath, download_name=f"{safe_slug(t['name'])}_deformer-stems.zip")
                return
            if path in ("/", "/index.html"):
                self.serve_static("index.html")
                return
            if path.startswith("/static/"):
                self.serve_static(path[len("/static/"):])
                return
            if path == "/favicon.ico":
                self.serve_static("favicon.svg")
                return
            self.send_error_json(404, "not found")
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception as exc:  # noqa: BLE001
            log("GET error:", traceback.format_exc())
            try:
                self.send_error_json(500, str(exc))
            except Exception:  # noqa: BLE001
                pass

    # ---- POST
    def do_POST(self) -> None:  # noqa: N802
        parts = urllib.parse.urlsplit(self.path)
        path = urllib.parse.unquote(parts.path)
        try:
            if path == "/api/tracks":
                self.handle_upload(urllib.parse.parse_qs(parts.query))
                return
            body = self.read_json_body()
            if path == "/api/queue/start":
                ids = body.get("ids")
                if isinstance(ids, str):
                    ids = [ids]
                if ids is not None and not isinstance(ids, list):
                    ids = None
                added = enqueue(ids)
                self.send_json({"ok": True, "queued": added})
                return
            if path == "/api/queue/stop":
                stop_all()
                self.send_json({"ok": True})
                return
            m = re.fullmatch(r"/api/tracks/([0-9a-f]+)/(cancel|open-folder|rerun)", path)
            if m:
                tid, action = m.group(1), m.group(2)
                if action == "cancel":
                    self.send_json({"ok": cancel_track(tid)})
                elif action == "rerun":
                    self.send_json({"ok": True, "queued": enqueue([tid])})
                else:
                    with LOCK:
                        t = find_track(tid)
                        outdir = t.get("output_dir") if t else None
                    if not outdir or not Path(outdir).exists():
                        self.send_error_json(404, "results folder not found")
                        return
                    if sys.platform == "win32":
                        os.startfile(outdir)  # noqa: S606
                    elif sys.platform == "darwin":
                        subprocess.Popen(["open", outdir])
                    else:
                        subprocess.Popen(["xdg-open", outdir])
                    self.send_json({"ok": True})
                return
            if path == "/api/settings":
                with LOCK:
                    if "model" in body:
                        mid = body.get("model")
                        if mid not in MODELS:
                            self.send_error_json(400, "unknown model")
                            return
                        STATE["selected_model"] = mid
                    if "performance" in body:
                        perf = body.get("performance")
                        if perf not in PERF_PRESETS:
                            self.send_error_json(400, "unknown performance preset")
                            return
                        STATE["performance"] = perf
                    if "outputs" in body:
                        outputs = normalize_outputs(body.get("outputs"))
                        if not outputs:
                            self.send_error_json(400, "Выберите хотя бы один стэм")
                            return
                        STATE["outputs"] = outputs
                    persist_state()
                self.send_json({"ok": True, "selected_model": STATE.get("selected_model", "s"),
                                "performance": STATE.get("performance", "eco"),
                                "outputs": STATE.get("outputs", DEFAULT_OUTPUTS)})
                return
            if path == "/api/models/download":
                mid = body.get("id") or body.get("model") or "s"
                ok, msg = start_model_download(mid)
                if ok:
                    self.send_json({"ok": True, "status": msg})
                else:
                    self.send_error_json(400, msg)
                return
            self.send_error_json(404, "not found")
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception as exc:  # noqa: BLE001
            log("POST error:", traceback.format_exc())
            try:
                self.send_error_json(500, str(exc))
            except Exception:  # noqa: BLE001
                pass

    # ---- DELETE
    def do_DELETE(self) -> None:  # noqa: N802
        path = urllib.parse.unquote(urllib.parse.urlsplit(self.path).path)
        m = re.fullmatch(r"/api/tracks/([0-9a-f]+)", path)
        try:
            if not m:
                self.send_error_json(404, "not found")
                return
            tid = m.group(1)
            cancel_track(tid)
            with LOCK:
                STATE["tracks"] = [t for t in STATE["tracks"] if t["id"] != tid]
                persist_state()
            self.send_json({"ok": True})
        except Exception as exc:  # noqa: BLE001
            self.send_error_json(500, str(exc))

    # ---- upload
    def handle_upload(self, query: dict) -> None:
        if "chunked" in (self.headers.get("Transfer-Encoding") or "").lower():
            self.send_error_json(411, "chunked upload is not supported")
            return
        try:
            length = int(self.headers.get("Content-Length") or "0")
        except ValueError:
            length = 0
        if length <= 0:
            self.send_error_json(411, "empty file")
            return
        if length > 2 * 1024**3:
            self.send_error_json(413, "file is too large (max 2 GB)")
            return
        raw_name = (query.get("name") or ["audio.wav"])[0]
        name = Path(raw_name.replace("\\", "/")).name.strip() or "audio.wav"
        ext = Path(name).suffix.lower()
        if ext not in ALLOWED_EXT:
            self.send_error_json(400, f"формат {ext or 'без расширения'} не поддерживается: "
                                      f"WAV, FLAC, MP3, OGG, OPUS, AIFF")
            return
        tid = uuid.uuid4().hex[:10]
        dest = UPLOAD_DIR / f"{tid}_{safe_slug(name)}{ext}"
        try:
            left = length
            with open(dest, "wb") as f:
                while left > 0:
                    chunk = self.rfile.read(min(1024 * 512, left))
                    if not chunk:
                        break
                    f.write(chunk)
                    left -= len(chunk)
            if left > 0:
                raise IOError("upload interrupted")
            import soundfile as sf  # local probe only; backend stays light otherwise
            info = sf.info(str(dest))
            duration = float(info.frames) / float(info.samplerate)
            track = {
                "id": tid, "name": name, "path": str(dest), "size": length,
                "duration": round(duration, 3), "sr": int(info.samplerate),
                "channels": int(info.channels), "status": "ready",
                "progress": 0.0, "stage": "ready", "error": None,
                "created_at": time.time(), "stems": [], "instrumental": None,
                "model_used": None, "elapsed": None,
            }
            with LOCK:
                STATE["tracks"].insert(0, track)
                persist_state()
            self.send_json({"track": public_track(track)})
        except Exception as exc:  # noqa: BLE001
            try:
                dest.unlink(missing_ok=True)
            except Exception:  # noqa: BLE001
                pass
            log("upload error:", traceback.format_exc())
            self.send_error_json(400, f"Не удалось прочитать аудио: {exc}")


def build_zip(t: dict) -> Path:
    outdir = Path(t["output_dir"])
    with LOCK:
        zpath = ZIP_DIR / f"{t['id']}.zip"
    files = [outdir / f"{name}.wav" for name in SOURCES] + [outdir / "instrumental.wav"]
    meta = outdir / "deformer-studio.json"
    if meta.exists():
        files.append(meta)
    newest = max((p.stat().st_mtime for p in files if p.exists()), default=0)
    if zpath.exists() and zpath.stat().st_mtime >= newest:
        return zpath
    tmp = zpath.with_suffix(".tmp")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, compresslevel=1) as zf:
        for p in files:
            if p.exists():
                zf.write(p, arcname=f"{safe_slug(t['name'])}/{p.name}")
    os.replace(tmp, zpath)
    return zpath


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def handle_error(self, request, client_address) -> None:
        # Browsers routinely close keep-alive sockets / abort audio range requests;
        # those resets are not errors worth a traceback on the console.
        exc = sys.exc_info()[0]
        if exc in (ConnectionResetError, ConnectionAbortedError, BrokenPipeError):
            return
        super().handle_error(request, client_address)


def pick_port(start: int) -> int:
    port = start
    for _ in range(30):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", port))
                return port
            except OSError:
                port += 1
    raise RuntimeError("no free port")


def main() -> int:
    ap = argparse.ArgumentParser(description="DeFormer Studio local server")
    ap.add_argument("--port", type=int, default=int(os.environ.get("DEFORMER_STUDIO_PORT", "8765")))
    ap.add_argument("--no-browser", action="store_true")
    ap.add_argument("--device", default=os.environ.get("DEFORMER_STUDIO_DEVICE", "auto"),
                    choices=["auto", "cuda", "cpu"])
    args = ap.parse_args()
    ensure_dirs()
    load_state()
    SERVER_INFO["device"] = args.device
    port = pick_port(args.port)
    url = f"http://127.0.0.1:{port}/"
    SERVER_INFO["url"] = url
    try:
        httpd = Server(("127.0.0.1", port), AppHandler)
    except OSError:
        port = pick_port(port + 1)
        url = f"http://127.0.0.1:{port}/"
        SERVER_INFO["url"] = url
        httpd = Server(("127.0.0.1", port), AppHandler)
    threading.Thread(target=dispatcher_loop, daemon=True, name="dispatcher").start()
    gpu = f"{GPU_INFO['name']} · {GPU_INFO['vram_gb']} GB" if GPU_INFO else "GPU не найден"
    log(f"v{VERSION} · {gpu} · {url}")
    log(f"models: {MODEL_DIR}")
    log(f"results: {RESULT_ROOT}")
    if not args.no_browser:
        threading.Timer(0.7, lambda: webbrowser.open(url)).start()

    def _shutdown(*_a) -> None:
        SHUTTING_DOWN.set()
        try:
            with LOCK:
                kill_proc(RUNNING.get("proc"))
        except Exception:  # noqa: BLE001
            pass
        try:
            httpd.shutdown()
        except Exception:  # noqa: BLE001
            pass

    try:
        httpd.serve_forever(poll_interval=0.4)
    except KeyboardInterrupt:
        pass
    finally:
        SHUTTING_DOWN.set()
        kill_proc(RUNNING.get("proc"))
        with LOCK:
            persist_state()
        httpd.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
