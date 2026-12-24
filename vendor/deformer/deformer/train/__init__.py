# Copyright (c) Meta Platforms, Inc. and affiliates.
# All rights reserved.
#
# This source code is licensed under the license found in the
# LICENSE file in the root directory of this source tree.
"""Training: the generic loop and the separation / adversarial trainers."""
from .adversarial import AdversarialTrainer
from .separation import SeparationTrainer
from .trainer import Trainer

TRAINERS = {"separation": SeparationTrainer, "adversarial": AdversarialTrainer}

__all__ = ["TRAINERS", "AdversarialTrainer", "SeparationTrainer", "Trainer"]
