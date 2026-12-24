# Changelog

All notable changes to this project are documented in this file.

## [Unreleased]

- Memory-bounded inference on consumer GPUs: evaluation now chunks independent attention rows,
  MLP tokens and decoder slots (`--attn-chunk`, `--mlp-chunk`, `--slot-chunk` in the CLI,
  defaults 32 / 32768 / 4). On an RTX 3060 12 GB the DeFormer-M peak dropped from 25.8 GB to
  7.36 GB per 4-second window; DeFormer-S runs in 4.61 GB. Results change only by bf16 rounding.
- Added `deformer_s.pt` download to the local checkpoints (46.0M, smaller/faster option).

## [1.0.0]

Open source release.

- DeFormer training (supervised pretraining and adversarial fine-tuning), evaluation and inference code.
- Checkpoints on Hugging Face: the paper model `deformer_paper.pt` and its adversarial fine-tune
  `deformer_paper_adv.pt`, DeFormer-S `deformer_s.pt` and DeFormer-M `deformer_m.pt`.
