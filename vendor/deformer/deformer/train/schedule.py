# Copyright (c) Meta Platforms, Inc. and affiliates.
# All rights reserved.
#
# This source code is licensed under the license found in the
# LICENSE file in the root directory of this source tree.
"""Learning-rate schedule: linear warmup, then constant, cosine, or warmup-stable-decay to a floor."""
from __future__ import annotations

import math


def lr_at(step: int, lr: float, warmup: int, total: int, decay: str = "none", min_lr: float = 0.0,
          decay_steps: int = 0) -> float:
    """Learning rate at optimizer step `step`.

    decay="none": warmup then constant `lr`; decay="cosine": warmup then cosine
    from `lr` down to `min_lr` at step `total`; decay="wsd": warmup, constant,
    then cosine down to `min_lr` over the final `decay_steps` steps.
    """
    if step < warmup:
        return lr * (step + 1) / warmup
    if decay == "none":
        return lr
    start = total - decay_steps if decay == "wsd" else warmup
    if step < start:
        return lr
    progress = min(1.0, (step - start) / max(1, total - start))
    return min_lr + 0.5 * (lr - min_lr) * (1 + math.cos(math.pi * progress))
