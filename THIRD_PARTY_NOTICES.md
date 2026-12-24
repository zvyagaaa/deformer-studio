# Third-party notices

DeFormer Studio is MIT-licensed (see `LICENSE`), **except** for the vendored files and model
weights listed below.

## DeFormer — code and weights

- **Project:** DeFormer: Latent-Based Music Source Separation Beyond Four Stems
- **Authors:** Or Tal, Yossi Adi; Meta Platforms, Inc. and affiliates
- **Upstream code:** <https://github.com/facebookresearch/DeFormer>
- **Project page:** <https://facebookresearch.github.io/DeFormer/>
- **Paper:** <https://arxiv.org/abs/2612.27220>
- **Weights:** <https://huggingface.co/facebook/DeFormer> — `deformer_s.pt` (46.0M params),
  `deformer_m.pt` (152.5M params), `deformer_paper.pt`, `deformer_paper_adv.pt`
- **License:** Creative Commons Attribution-NonCommercial 4.0 International
  (**CC-BY-NC-4.0**) — full text is in [`vendor/deformer/LICENSE`](vendor/deformer/LICENSE)
  (Copyright (c) Meta Platforms, Inc. and affiliates, All rights reserved).

The vendored copy lives in `vendor/deformer/` and is modified for low-VRAM inference and
progress reporting. The original license header is preserved in every source file. Summary
of local modifications (2026-12-24):

- `deformer/model/layers.py`, `deformer/model/blocks.py`, `deformer/model/deformer.py`:
  evaluation-only chunking of attention rows, MLP tokens and decode slots; in-place residual
  additions in the chunked path (`set_inference_chunk_sizes`, `slot_chunk`, per-slot readout
  offset).
- `deformer/inference.py`: `Separator` exposes `attn_chunk` / `mlp_chunk` / `slot_chunk`
  (defaults 32 / 32768 / 4); optional `progress(done, total)` callback in `separate_tensor`
  and `separate`.
- `deformer/cli.py`: `--attn-chunk`, `--mlp-chunk`, `--slot-chunk` flags.
- `README.md` / `CHANGELOG.md`: notes about the memory-bounded inference.

Model weights are **not** redistributed in this repository. The app (or
`scripts/download_model.py`) downloads them from the upstream Hugging Face repository and
verifies their SHA-256 against the official `checksums.sha256`:

| File | SHA-256 |
|---|---|
| `deformer_s.pt` | `b29e871046261030f0d8a589d7d5f6db57b5779897cd9c0c4ede0c9f18dd2718` |
| `deformer_m.pt` | `71e7349625f591af13ecfb2a6dee3411f80609be7066bb278826ef0952d6f7ae` |

Attribution: if you reuse DeFormer code or weights, credit the DeFormer authors and keep the
CC-BY-NC-4.0 notice. The CC-BY-NC-4.0 license covers DeFormer, not the separate MIT-licensed
DeFormer Studio application code. DeFormer means non-commercial use only.

## G-Labs Music Forge — UX inspiration only

The interface was inspired by the idea of a queue → results workflow in
[G-Labs Music Forge](https://github.com/duckmartians/G-Labs-Music-Forge). **No code, assets,
screenshots, strings or model files from G-Labs Music Forge are included or copied here.**
Their public repository contains only a README and screenshots; the installed application was
not decompiled or reused in this project.

## Runtime dependencies (not vendored, installed by pip)

- PyTorch / torchaudio — BSD-style license, <https://github.com/pytorch/pytorch>
- NumPy — BSD-3-Clause
- soundfile + libsndfile — BSD-3-Clause / LGPL-2.1 (libsndfile is dynamically bundled by the
  `soundfile` wheel)
- pywebview (with pythonnet / clr-loader) — BSD-3-Clause, <https://github.com/r0x0r/pywebview>;
  uses Microsoft Edge WebView2 runtime already present on Windows 11
- PyInstaller — GPL-2.0-or-later with a bootloader exception (build tool only)
- Pillow — HPND (used for the app icon)
- pytest (dev only) — MIT

## Audio used for screenshots

The 10-second `test_song.wav` used during local development is not included in this repository.
Screenshots show those local test results.
