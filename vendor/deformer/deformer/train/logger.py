# Copyright (c) Meta Platforms, Inc. and affiliates.
# All rights reserved.
#
# This source code is licensed under the license found in the
# LICENSE file in the root directory of this source tree.
"""Metric logging to a local text file and, if configured, Weights & Biases."""
from __future__ import annotations

import json
import time
import typing as tp
from pathlib import Path

from omegaconf import DictConfig, OmegaConf


class Logger:
    """Writes metrics as JSON lines to run_dir/metrics.jsonl and mirrors them to wandb.

    wandb is enabled by `env.wandb.mode` (online / offline / disabled); the run id
    is `wandb_id` if set, else the experiment name, so a resumed job keeps appending
    to the same run.
    """

    def __init__(self, cfg: DictConfig, run_dir: Path):
        self.file = open(run_dir / "metrics.jsonl", "a")
        self.text_file = open(run_dir / "train.log", "a")
        self.wandb = None
        wcfg = cfg.env.get("wandb", {})
        if wcfg.get("mode", "disabled") != "disabled":
            import wandb
            kwargs = dict(project=wcfg.get("project", "deformer"), entity=wcfg.get("entity"), name=cfg.name,
                          id=cfg.get("wandb_id") or cfg.name, resume="allow", dir=str(run_dir),
                          config=OmegaConf.to_container(cfg))
            self.wandb = self._init_wandb(wandb, wcfg.mode, kwargs)

    def _init_wandb(self, wandb, mode: str, kwargs: dict):
        """Start wandb in `mode`, falling back to offline, then to no wandb: logging never stops training."""
        for attempt in dict.fromkeys([mode, "offline"]):
            try:
                return wandb.init(mode=attempt, **kwargs)
            except Exception as err:                    # e.g. no network on compute nodes
                self.text(f"wandb {attempt} failed ({err})")
                wandb.teardown()                        # release the half-started run before retrying
        self.text("wandb disabled; metrics are in metrics.jsonl only")
        return None

    def log(self, metrics: tp.Dict[str, float], step: int) -> None:
        """Record metrics at `step`."""
        self.file.write(json.dumps({"step": step, "time": time.time(), **metrics}) + "\n")
        self.file.flush()
        if self.wandb is not None:
            self.wandb.log(metrics, step=step)

    def text(self, message: str) -> None:
        """Print and record a timestamped message."""
        line = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {message}"
        print(line, flush=True)
        self.text_file.write(line + "\n")
        self.text_file.flush()
