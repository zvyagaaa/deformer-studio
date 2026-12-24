# Copyright (c) Meta Platforms, Inc. and affiliates.
# All rights reserved.
#
# This source code is licensed under the license found in the
# LICENSE file in the root directory of this source tree.
"""Separation metrics: SI-SDR (training-time model selection) and cSDR (the paper's evaluation)."""
from __future__ import annotations

import math
import typing as tp

import numpy as np
import torch


def si_sdr(est: torch.Tensor, ref: torch.Tensor, eps: float = 1e-8) -> torch.Tensor:
    """Scale-invariant SDR in dB over the flattened channels/time of each row: [..., C, L] -> [...]."""
    est = est.flatten(-2).float()
    ref = ref.flatten(-2).float()
    est = est - est.mean(-1, keepdim=True)
    ref = ref - ref.mean(-1, keepdim=True)
    proj = (est * ref).sum(-1, keepdim=True) / (ref.pow(2).sum(-1, keepdim=True) + eps) * ref
    return 10 * torch.log10(proj.pow(2).sum(-1) / ((est - proj).pow(2).sum(-1) + eps) + eps)


def target_to_interference_db(ref: np.ndarray, mix: np.ndarray) -> float:
    """10 log10(|ref|^2 / |mix - ref|^2): how much a reference dominates its mixture."""
    energy, rest = float(np.sum(ref ** 2)), float(np.sum((mix - ref) ** 2))
    if energy == 0:
        return -math.inf
    return math.inf if rest == 0 else 10 * math.log10(energy / rest)


def csdr(refs: tp.Dict[str, np.ndarray], ests: tp.Dict[str, np.ndarray], sample_rate: int = 44100,
         silence: float = 1e-6) -> tp.Dict[str, float]:
    """Chunk-level SDR as in the paper: BSSEval v4 on 1 s frames, median over frames.

    refs / ests: slot -> [L, C]. Silent references or estimates (energy <= `silence`) score
    NaN; the remaining sources are evaluated jointly.
    """
    import museval
    scores = {k: math.nan for k in refs}
    keep = [k for k in refs if np.sum(refs[k] ** 2) > silence and np.sum(ests[k] ** 2) > silence]
    if not keep:
        return scores
    sdr, *_ = museval.evaluate(np.stack([refs[k] for k in keep]), np.stack([ests[k] for k in keep]),
                               win=sample_rate, hop=sample_rate)
    for k, frames in zip(keep, sdr):
        scores[k] = float(np.nanmedian(frames)) if np.isfinite(frames).any() else math.nan
    return scores
