# Copyright (c) Meta Platforms, Inc. and affiliates.
# All rights reserved.
#
# This source code is licensed under the license found in the
# LICENSE file in the root directory of this source tree.
"""Modular YAML configs.

An experiment file names one file per config group and may override any key:

    # configs/experiment/deformer_m_pretrain.yaml
    defaults: {model: deformer_m, data: moisesdb, train: pretrain, eval: moisesdb}
    name: deformer_m_pretrain
    train: {lr: 3.0e-4}

`load_config` loads `configs/<group>/<name>.yaml` into `cfg.<group>` (a group file
may start from a sibling with `defaults_from: <name>`), merges
the experiment's own keys on top, attaches the machine-local `env.yaml` as
`cfg.env` (so group files can refer to `${env.data_root}`), then applies
command-line overrides such as `train.batch_size=128`.

`env.yaml` holds every machine-local path and nothing else; `check_env` (run by
`pixi run setup` and before training) reports the entries that are still unset.
"""
from __future__ import annotations

import os
import typing as tp
from pathlib import Path

from omegaconf import DictConfig, OmegaConf

REPO_DIR = Path(__file__).resolve().parent.parent
CONFIG_DIR = REPO_DIR / "configs"
ASSETS_DIR = REPO_DIR / "assets"
# Window sets shipped in assets/: name -> (set JSON, env.yaml key of the audio root).
BUNDLED_EVAL_SETS = {"moisesdb_test_windows": (ASSETS_DIR / "moisesdb" / "moisesdb_test_windows.json",
                                               "moisesdb_root")}


def env_path() -> Path:
    """Machine-local pointers: $DEFORMER_ENV, else configs/env.yaml."""
    return Path(os.environ.get("DEFORMER_ENV", CONFIG_DIR / "env.yaml"))


def load_env() -> DictConfig:
    """Read env.yaml (an empty config if there is none yet)."""
    return OmegaConf.load(env_path()) if env_path().exists() else OmegaConf.create({})


def check_env(env: DictConfig, data_key: tp.Optional[str] = None) -> tp.List[str]:
    """Problems with env.yaml, one message each; empty when usable.

    `manifest_dir` and `runs_dir` are always required; `data_key` names the audio root a run
    reads (`data_root` or `moisesdb_root`). Without it, at least one of the two must be set.
    """
    def unset(key: str) -> bool:
        return env.get(key) in (None, "") or str(env.get(key)).startswith("/path/to")

    problems = [f"{key} is not set" for key in ("manifest_dir", "runs_dir") if unset(key)]
    data_keys = [data_key] if data_key else ["data_root", "moisesdb_root"]
    if all(unset(key) for key in data_keys):
        problems.append(" or ".join(data_keys) + " is not set")
    for key in data_keys:
        if not unset(key) and not Path(env[key]).is_dir():
            problems.append(f"{key}: {env[key]} is not a directory")
    return problems


def resolve_eval_set(env: DictConfig, name: str) -> tp.Tuple[str, str]:
    """(window-set JSON, audio root) for a set name: env.yaml `eval_sets`, a bundled set, or a JSON path."""
    entry = (env.get("eval_sets") or {}).get(name)
    if entry is not None:
        return (entry, env.data_root) if isinstance(entry, str) else (entry.path, entry.root)
    if name in BUNDLED_EVAL_SETS:
        path, root_key = BUNDLED_EVAL_SETS[name]
        return str(path), env[root_key]
    return name, env.data_root


def load_group(group: str, name: str) -> DictConfig:
    """Load configs/<group>/<name>.yaml; a `defaults_from: <other>` key inherits from a sibling file."""
    cfg = OmegaConf.load(CONFIG_DIR / group / f"{name}.yaml")
    base = cfg.pop("defaults_from", None)
    return OmegaConf.merge(load_group(group, base), cfg) if base else cfg


def load_config(experiment: tp.Union[str, Path], overrides: tp.Sequence[str] = ()) -> DictConfig:
    """Compose an experiment config (path, or a name under configs/experiment/)."""
    path = Path(experiment)
    if not path.exists():
        path = CONFIG_DIR / "experiment" / f"{experiment}.yaml"
    exp = OmegaConf.load(path)
    groups = exp.pop("defaults", {})
    cfg = OmegaConf.create({g: load_group(g, n) for g, n in groups.items()})
    cfg = OmegaConf.merge(cfg, exp)
    cfg.env = load_env()
    cfg = OmegaConf.merge(cfg, OmegaConf.from_dotlist(list(overrides)))
    OmegaConf.resolve(cfg)
    return cfg
