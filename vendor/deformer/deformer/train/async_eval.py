# Copyright (c) Meta Platforms, Inc. and affiliates.
# All rights reserved.
#
# This source code is licensed under the license found in the
# LICENSE file in the root directory of this source tree.
"""Asynchronous evaluation: training drops a weights snapshot and launches an evaluation
job (by default a Slurm job); results come back as JSON files that the trainer picks up
and logs, so the expensive test-set evaluation never blocks training.

It is opt-in (`eval.async_eval=true`) and tested on Slurm clusters only.
"""
from __future__ import annotations

import json
import shlex
import shutil
import subprocess
import typing as tp
from pathlib import Path

from ..inference import export_checkpoint
from ..model import DeFormer


class AsyncEvaluator:
    """Launch evaluation of snapshots and collect their results.

    Args:
        run_dir: experiment directory; snapshots go to `snapshots/`, results to `evals/`.
        command: shell command template with {checkpoint}, {output} and {step}
            placeholders, e.g. "sbatch scripts/slurm/eval.sbatch {checkpoint} {output}".
            Empty or None disables asynchronous evaluation.
    """

    def __init__(self, run_dir: Path, command: tp.Optional[str]):
        self.snapshots = run_dir / "snapshots"
        self.results = run_dir / "evals"
        self.command = command
        self.seen: tp.Set[str] = set()
        self.pending: tp.List[tp.Tuple[int, subprocess.Popen, Path]] = []

    def check(self) -> None:
        """Raise at start-up when the launch command cannot work, instead of at the first evaluation."""
        if not self.command:
            return
        argv = shlex.split(self.command)
        if shutil.which(argv[0]) is None:
            raise RuntimeError(
                f"eval.async_eval=true launches `{argv[0]}`, which is not on PATH. Asynchronous evaluation "
                "is tested on Slurm clusters only: train with eval.async_eval=false (the default) and score "
                "checkpoints afterwards with scripts/evaluate.py.")
        unset = [a for a in argv if a == "None" or a.endswith("=None")]
        if unset:
            raise RuntimeError(
                f"eval.async_command has unset values ({' '.join(unset)}): set slurm.partition, slurm.account "
                "and slurm.eval_qos in env.yaml, or override eval.async_command.")

    def submit(self, model: DeFormer, step: int) -> None:
        """Snapshot the weights and launch the evaluation command (non-blocking)."""
        if not self.command:
            return
        self.snapshots.mkdir(parents=True, exist_ok=True)
        self.results.mkdir(parents=True, exist_ok=True)
        ckpt = self.snapshots / f"step_{step:07d}.pt"
        export_checkpoint(model, ckpt)
        cmd = self.command.format(checkpoint=ckpt, output=self.results / f"step_{step:07d}.json", step=step)
        log = self.results / f"step_{step:07d}.launch.log"      # the launcher's output, kept for failures
        with open(log, "w") as f:
            proc = subprocess.Popen(shlex.split(cmd), stdout=f, stderr=subprocess.STDOUT, start_new_session=True)
        self.pending.append((step, proc, log))

    def launch_errors(self) -> tp.List[str]:
        """One message per launch command that has exited with an error since the last call."""
        errors, running = [], []
        for step, proc, log in self.pending:
            code = proc.poll()
            if code is None:
                running.append((step, proc, log))
            elif code != 0:
                errors.append(f"evaluation launch for step {step} failed (exit {code}), see {log}")
        self.pending = running
        return errors

    def poll(self) -> tp.List[tp.Tuple[int, dict]]:
        """Results that appeared since the last call, as (step, summary) pairs."""
        new = []
        for path in sorted(self.results.glob("step_*.json")) if self.results.exists() else []:
            if path.name not in self.seen:
                self.seen.add(path.name)
                new.append((int(path.stem.split("_")[1]), json.loads(path.read_text())["summary"]))
        return new
