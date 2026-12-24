"""Download a DeFormer checkpoint from Hugging Face and verify its SHA-256.

Usage:  python scripts/download_model.py s      # DeFormer-S, ~184 MB
        python scripts/download_model.py m      # DeFormer-M, ~610 MB
"""
from __future__ import annotations

import argparse
import hashlib
import sys
import time
import urllib.request
from pathlib import Path

MODELS = {
    "s": ("deformer_s.pt", 184163829,
          "b29e871046261030f0d8a589d7d5f6db57b5779897cd9c0c4ede0c9f18dd2718"),
    "m": ("deformer_m.pt", 610106807,
          "71e7349625f591af13ecfb2a6dee3411f80609be7066bb278826ef0952d6f7ae"),
}
ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("model", nargs="?", default="s", choices=["s", "m"])
    ap.add_argument("--out", default=str(ROOT / "models"))
    args = ap.parse_args()
    filename, size, sha = MODELS[args.model]
    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)
    dest = outdir / filename
    if dest.exists() and dest.stat().st_size == size:
        h = hashlib.sha256()
        with open(dest, "rb") as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b""):
                h.update(chunk)
        if h.hexdigest().lower() == sha:
            print(f"{filename} already downloaded and verified.")
            return 0
    url = f"https://huggingface.co/facebook/DeFormer/resolve/main/{filename}"
    tmp = dest.with_suffix(dest.suffix + ".part")
    print(f"Downloading {url}\n  -> {dest} ({size / 1024 / 1024:.0f} MB)")
    h = hashlib.sha256()
    done = 0
    t0 = time.time()
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "DeFormerStudio/0.1"})
        with urllib.request.urlopen(req, timeout=120) as resp, open(tmp, "wb") as f:
            while True:
                chunk = resp.read(1024 * 1024)
                if not chunk:
                    break
                f.write(chunk)
                h.update(chunk)
                done += len(chunk)
                if done % (8 * 1024 * 1024) < 1024 * 1024 or done == size:
                    speed = done / 1024 / 1024 / max(0.001, time.time() - t0)
                    print(f"\r  {done / 1024 / 1024:6.1f} / {size / 1024 / 1024:.0f} MB  ({speed:.1f} MB/s)", end="", flush=True)
        print()
        if h.hexdigest().lower() != sha:
            raise RuntimeError(f"SHA-256 mismatch: got {h.hexdigest()}, expected {sha}")
        tmp.replace(dest)
        print(f"OK: {filename} verified.")
        return 0
    except Exception as exc:  # noqa: BLE001
        try:
            tmp.unlink(missing_ok=True)
        except Exception:  # noqa: BLE001
            pass
        print(f"\nDownload failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
