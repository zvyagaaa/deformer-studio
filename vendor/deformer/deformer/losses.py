# Copyright (c) Meta Platforms, Inc. and affiliates.
# All rights reserved.
#
# This source code is licensed under the license found in the
# LICENSE file in the root directory of this source tree.
"""Training objective: per-slot reconstruction, absent-slot leakage, mixture heads, and the gradient balancer.

Shapes: B items, K slots, C audio channels, L samples.
* `present` [B, K] bool marks slots that have a stem in the mixture; absent
  slots have an all-zero target.
* Reconstruction terms are computed on present (item, slot) rows. The
  spectral terms (mel, complex STFT) see at most `spec_rows_per_item` random
  audible present rows per item, which bounds memory; L1 sees all of them.
* `absent` penalises energy emitted on absent slots, relative to the mixture.
* `remix` scores the sum of the present-slot estimates against the mixture;
  `additivity` scores the decoded sum of present-slot latents against it.

`Balancer` turns the per-bucket losses into one gradient on the model output:
each bucket's gradient is normalised by a running average of its norm and
scaled by its weight share, so the configured weights are gradient shares and
the raw loss scales do not matter.
"""
from __future__ import annotations

import typing as tp

import torch
import torch.nn.functional as F
import torchaudio
from torch import nn


def _frame_pad(x: torch.Tensor, n_fft: int, hop: int) -> torch.Tensor:
    """Reflect-pad (n_fft - hop) / 2 per side, then zero-pad the end to a whole number of frames."""
    pad = (n_fft - hop) // 2
    x = F.pad(x, (pad, pad), mode="reflect")
    n_frames = -(-(x.shape[-1] - n_fft) // hop) + 1
    return F.pad(x, (0, (n_frames - 1) * hop + n_fft - x.shape[-1]))


class SpectralTransforms(nn.Module):
    """Linear power mel spectrogram and multi-resolution complex STFTs, computed in fp32."""

    def __init__(self, sample_rate: int = 44100, mel_fft: int = 1024, mel_hop: int = 256,
                 n_mels: int = 64, stft_ffts: tp.Sequence[int] = (512, 1024, 2048)):
        super().__init__()
        self.mel_fft, self.mel_hop = mel_fft, mel_hop
        self.mel = torchaudio.transforms.MelSpectrogram(
            sample_rate, n_fft=mel_fft, hop_length=mel_hop, n_mels=n_mels, center=False, power=2.0)
        self.stft_ffts = list(stft_ffts)
        for n in self.stft_ffts:
            self.register_buffer(f"window_{n}", torch.hann_window(n), persistent=False)

    def mel_spec(self, x: torch.Tensor) -> torch.Tensor:
        """x [N, C, L] -> [N, C, n_mels, frames]."""
        with torch.autocast(x.device.type, enabled=False):
            return self.mel(_frame_pad(x.float(), self.mel_fft, self.mel_hop))

    def complex_specs(self, x: torch.Tensor) -> tp.List[torch.Tensor]:
        """x [N, C, L] -> one complex spectrogram [N*C, F, frames] per resolution."""
        out = []
        with torch.autocast(x.device.type, enabled=False):
            for n in self.stft_ffts:
                hop = n // 4
                flat = _frame_pad(x.float(), n, hop).flatten(0, 1)
                out.append(torch.stft(flat, n, hop, window=getattr(self, f"window_{n}"),
                                      center=False, return_complex=True))
        return out


class ReconstructionLoss(nn.Module):
    """Per-row distances between estimates and references, each [N, C, L] -> [N]."""

    def __init__(self, transforms: SpectralTransforms):
        super().__init__()
        self.tf = transforms

    def l1(self, est: torch.Tensor, ref: torch.Tensor) -> torch.Tensor:
        """Mean absolute waveform error per row."""
        return (est.float() - ref.float()).abs().flatten(1).mean(1)

    def mel(self, est: torch.Tensor, ref: torch.Tensor) -> torch.Tensor:
        """Mean absolute error between linear power mel spectrograms per row."""
        return (self.tf.mel_spec(est) - self.tf.mel_spec(ref)).abs().flatten(1).mean(1)

    def cstft(self, est: torch.Tensor, ref: torch.Tensor) -> torch.Tensor:
        """Mean over resolutions of the RMS of the complex STFT difference."""
        n = est.shape[0]
        per_res = [((e - r).abs().pow(2).reshape(n, -1).mean(1) + 1e-12).sqrt()
                   for e, r in zip(self.tf.complex_specs(est), self.tf.complex_specs(ref))]
        return torch.stack(per_res).mean(0)

    def mixture_head(self, est: torch.Tensor, ref: torch.Tensor) -> torch.Tensor:
        """The fixed l1 + mel + 2 * cstft mix used by the remix and additivity heads."""
        return self.l1(est, ref) + self.mel(est, ref) + 2 * self.cstft(est, ref)


class SeparationObjective(nn.Module):
    """Computes every loss bucket of the separation objective (no weighting; see `Balancer`).

    Args:
        spec_rows_per_item: max present rows per item that enter the spectral terms.
        spec_floor_db: rows quieter than this (reference RMS, dBFS) skip the spectral terms.
        silence_db: items whose mixture mean |x| is below this are ignored.
    """

    def __init__(self, sample_rate: int = 44100, spec_rows_per_item: int = 2,
                 spec_floor_db: float = -60.0, silence_db: float = -100.0):
        super().__init__()
        self.rec = ReconstructionLoss(SpectralTransforms(sample_rate))
        self.spec_rows_per_item = spec_rows_per_item
        self.spec_floor = 10 ** (spec_floor_db / 20)
        self.silence = 10 ** (silence_db / 20)

    def _spectral_rows(self, refs: torch.Tensor, present: torch.Tensor) -> torch.Tensor:
        """[B, K] bool: up to `spec_rows_per_item` random audible present slots per item."""
        rms = refs.float().pow(2).mean(dim=(-1, -2)).sqrt()                    # [B, K]
        eligible = present & (rms > self.spec_floor)
        score = torch.rand(present.shape, device=present.device).masked_fill(~eligible, -1.0)
        rank = score.argsort(dim=1, descending=True).argsort(dim=1)
        return eligible & (rank < self.spec_rows_per_item)

    def _absent(self, est: torch.Tensor, mix: torch.Tensor, absent: torch.Tensor) -> torch.Tensor:
        """Mean over absent rows of |mel(estimate)|_1 / |mel(mixture)|_1."""
        b_idx = absent.nonzero()[:, 0]
        leak = self.rec.tf.mel_spec(est[absent]).abs().flatten(1).sum(1)
        ref = self.rec.tf.mel_spec(mix).abs().flatten(1).sum(1).clamp_min(1e-4)
        return (leak / ref[b_idx]).mean()

    def forward(self, stems: torch.Tensor, refs: torch.Tensor, mix: torch.Tensor,
                present: torch.Tensor, probe: tp.Optional[torch.Tensor] = None) -> tp.Dict[str, torch.Tensor]:
        """stems/refs [B, K, C, L], mix [B, C, L], present [B, K] bool, probe [B, C, L] -> {bucket: scalar}."""
        audible = mix.abs().flatten(1).mean(1) > self.silence                  # [B]
        present = present & audible[:, None]
        absent = ~present & audible[:, None]
        spec = self._spectral_rows(refs, present)
        losses = {}
        if present.any():
            losses["l1"] = self.rec.l1(stems[present], refs[present]).mean()
            remix = (stems * present[:, :, None, None]).sum(1)
            losses["remix"] = self.rec.mixture_head(remix[audible], mix[audible]).mean()
        if spec.any():
            losses["mel"] = self.rec.mel(stems[spec], refs[spec]).mean()
            losses["cstft"] = self.rec.cstft(stems[spec], refs[spec]).mean()
        if absent.any():
            losses["absent"] = self._absent(stems, mix, absent)
        if probe is not None and audible.any():
            losses["additivity"] = self.rec.mixture_head(probe[audible], mix[audible]).mean()
        return losses


class Balancer:
    """Combine bucket gradients on a shared output tensor by fixed gradient shares.

    Inspired by AudioCraft's loss balancer (https://github.com/facebookresearch/audiocraft,
    `audiocraft/losses/balancer.py`).

    For bucket k with gradient g_k = dL_k/dy, the backward signal is
        sum_k  (w_k / sum_w) * total_norm * g_k / ema(|g_k|)
    where |g_k| is the per-item L2 norm averaged over the batch and the EMA is
    kept per process.

    Args:
        weights: bucket name -> weight (buckets missing from a step are skipped).
        total_norm: target norm of the combined gradient.
        ema_decay: decay of the running gradient-norm average.
    """

    def __init__(self, weights: tp.Mapping[str, float], total_norm: float = 1.0, ema_decay: float = 0.999):
        self.weights = dict(weights)
        self.total_norm = total_norm
        self.ema_decay = ema_decay
        self.norms: tp.Dict[str, float] = {}

    def _update_norm(self, name: str, norm: float) -> float:
        """Update and return the running average of bucket `name`'s gradient norm."""
        prev = self.norms.get(name)
        self.norms[name] = norm if prev is None else self.ema_decay * prev + (1 - self.ema_decay) * norm
        return self.norms[name]

    def backward(self, losses: tp.Mapping[str, torch.Tensor], y: torch.Tensor,
                 scale: float = 1.0) -> tp.Dict[str, float]:
        """Backpropagate the balanced combination of `losses` through `y`; returns per-bucket gradient norms."""
        active = {k: v for k, v in losses.items() if self.weights.get(k, 0) > 0 and v.requires_grad}
        grads = [torch.autograd.grad(loss, y, retain_graph=True)[0] for loss in active.values()]
        total_weight = sum(self.weights[k] for k in active)
        combined = torch.zeros_like(y)
        stats = {}
        for (name, _), grad in zip(active.items(), grads):
            norm = grad.flatten(1).norm(dim=1).mean().item()
            stats[f"gradnorm_{name}"] = norm
            ema = self._update_norm(name, norm)
            combined += grad * (self.weights[name] / total_weight * self.total_norm / (1e-12 + ema))
        y.backward(combined * scale)
        return stats

    def state_dict(self) -> dict:
        """Running gradient norms, for checkpointing."""
        return {"norms": dict(self.norms)}

    def load_state_dict(self, state: dict) -> None:
        """Restore running gradient norms."""
        self.norms = dict(state.get("norms", {}))
