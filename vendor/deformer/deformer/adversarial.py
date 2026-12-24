# Copyright (c) Meta Platforms, Inc. and affiliates.
# All rights reserved.
#
# This source code is licensed under the license found in the
# LICENSE file in the root directory of this source tree.
"""Multi-scale STFT discriminator and the hinge / feature-matching losses used for adversarial fine-tuning.

Inspired by the MS-STFT discriminator of EnCodec / AudioCraft
(https://github.com/facebookresearch/audiocraft, `audiocraft/adversarial/discriminators/msstftd.py`).
"""
from __future__ import annotations

import typing as tp

import torch
import torch.nn.functional as F
from torch import nn
from torch.nn.utils.parametrizations import weight_norm


def _conv(c_in: int, c_out: int, kernel: tp.Tuple[int, int], stride=(1, 1), dilation=(1, 1)) -> nn.Module:
    """Weight-normalised 2-D conv with 'same' padding along both axes."""
    padding = tuple((k - 1) * d // 2 for k, d in zip(kernel, dilation))
    return weight_norm(nn.Conv2d(c_in, c_out, kernel, stride, padding, dilation))


class STFTDiscriminator(nn.Module):
    """One discriminator over the complex STFT (real/imag as channels) at one resolution.

    Inspired by AudioCraft's `DiscriminatorSTFT` (see the module docstring).

    Input [N, C, L] waveform -> (logits [N, 1, frames', bins'], list of 5 feature maps).
    """

    def __init__(self, n_fft: int, channels: int = 2, filters: int = 32,
                 kernel: tp.Tuple[int, int] = (3, 9), dilations: tp.Sequence[int] = (1, 2, 4),
                 negative_slope: float = 0.3):
        super().__init__()
        self.n_fft, self.hop = n_fft, n_fft // 4
        self.register_buffer("window", torch.hann_window(n_fft), persistent=False)
        square = (kernel[0], kernel[0])
        layers = [_conv(2 * channels, filters, kernel)]
        layers += [_conv(filters, filters, kernel, stride=(1, 2), dilation=(d, 1)) for d in dilations]
        layers.append(_conv(filters, filters, square))
        self.layers = nn.ModuleList(layers)
        self.post = _conv(filters, 1, square)
        self.act = nn.LeakyReLU(negative_slope)

    def forward(self, x: torch.Tensor) -> tp.Tuple[torch.Tensor, tp.List[torch.Tensor]]:
        N, C, L = x.shape
        with torch.autocast(x.device.type, enabled=False):
            spec = torch.stft(x.float().reshape(N * C, L), self.n_fft, self.hop, window=self.window,
                              center=False, normalized=True, return_complex=True)
        z = torch.view_as_real(spec).view(N, C, *spec.shape[-2:], 2)        # [N, C, F, T, 2]
        z = z.permute(0, 1, 4, 3, 2).reshape(N, 2 * C, spec.shape[-1], spec.shape[-2])  # [N, 2C, T, F]
        fmaps = []
        for layer in self.layers:
            z = self.act(layer(z))
            fmaps.append(z)
        return self.post(z), fmaps


class MultiScaleSTFTDiscriminator(nn.Module):
    """Three STFT discriminators at n_fft 2048 / 512 / 128."""

    def __init__(self, n_ffts: tp.Sequence[int] = (2048, 512, 128), **kwargs):
        super().__init__()
        self.discriminators = nn.ModuleList([STFTDiscriminator(n, **kwargs) for n in n_ffts])

    def forward(self, x: torch.Tensor):
        """x [N, C, L] -> list of (logits, feature maps), one per resolution."""
        return [d(x) for d in self.discriminators]


class AdversarialLoss(nn.Module):
    """Hinge GAN + L1 feature matching, averaged over the sub-discriminators."""

    def __init__(self, discriminator: MultiScaleSTFTDiscriminator):
        super().__init__()
        self.discriminator = discriminator

    def generator_losses(self, fake: torch.Tensor, real: torch.Tensor) -> tp.Tuple[torch.Tensor, torch.Tensor]:
        """fake/real [N, C, L] -> (adversarial loss, feature-matching loss) for the generator."""
        adv, feat = 0.0, 0.0
        outs_fake = self.discriminator(fake)
        with torch.no_grad():
            outs_real = self.discriminator(real)
        for (logits, fmaps_fake), (_, fmaps_real) in zip(outs_fake, outs_real):
            adv = adv - logits.mean()
            feat = feat + sum(F.l1_loss(f, r) for f, r in zip(fmaps_fake, fmaps_real)) / len(fmaps_fake)
        n = len(outs_fake)
        return adv / n, feat / n

    def discriminator_loss(self, fake: torch.Tensor, real: torch.Tensor) -> torch.Tensor:
        """Hinge loss for the discriminator; `fake` must be detached."""
        loss = 0.0
        for (logit_fake, _), (logit_real, _) in zip(self.discriminator(fake), self.discriminator(real)):
            loss = loss + F.relu(1 - logit_real).mean() + F.relu(1 + logit_fake).mean()
        return loss / len(self.discriminator.discriminators)
