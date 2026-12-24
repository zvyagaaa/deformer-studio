# Copyright (c) Meta Platforms, Inc. and affiliates.
# All rights reserved.
#
# This source code is licensed under the license found in the
# LICENSE file in the root directory of this source tree.
"""Transformer primitives shared by the DeFormer blocks.

`JointAttention` is ordinary multi-head self-attention over a sequence that
the caller built by concatenating several *streams* (slots, or decoder/skip).
The streams share one weight set; what lets the attention tell them apart is
FIS-RoPE: a two-axis rotary embedding whose first axis is the flat position in
the concatenated sequence and whose second axis is the position inside the
stream (so token t of every stream carries the same relative phase).
"""
from __future__ import annotations

import typing as tp

import torch
import torch.nn.functional as F
from torch import nn


def stream_position_ids(n_streams: int, n_tokens: int) -> torch.Tensor:
    """FIS-RoPE ids for `n_streams` concatenated streams of `n_tokens` tokens.

    Returns:
        int64 tensor [n_streams * n_tokens, 2]: (flat position, in-stream position).
    """
    stream = torch.arange(n_streams).view(-1, 1).expand(n_streams, n_tokens)
    token = torch.arange(n_tokens).view(1, -1).expand(n_streams, n_tokens)
    flat = stream * n_tokens + token
    return torch.stack([flat.reshape(-1), token.reshape(-1)], dim=-1)


def pick_num_heads(dim: int, target_head_dim: int = 64) -> int:
    """Head count whose head dim is a multiple of 4 (two even RoPE axes) and closest to the target."""
    legal = [h for h in range(1, dim + 1) if dim % h == 0 and (dim // h) % 4 == 0]
    if not legal:
        raise ValueError(f"dim={dim} admits no head count with a head dim divisible by 4")
    return min(legal, key=lambda h: (abs(dim // h - target_head_dim), -h))


class RMSNorm(nn.Module):
    """RMS normalisation over the last axis with a learned scale (computed in fp32)."""

    def __init__(self, dim: int, eps: float = 1e-6):
        super().__init__()
        self.eps = eps
        self.scale = nn.Parameter(torch.ones(dim))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        xf = x.float()
        xf = xf * torch.rsqrt(xf.pow(2).mean(dim=-1, keepdim=True) + self.eps)
        return xf.to(x.dtype) * self.scale


class RotaryEmbedding(nn.Module):
    """Multi-axis rotary embedding: the head dim is split evenly over the id axes."""

    def __init__(self, head_dim: int, n_axes: int = 2, max_period: float = 10000.0):
        super().__init__()
        axis_dim = head_dim // n_axes
        assert axis_dim * n_axes == head_dim and axis_dim % 2 == 0, (head_dim, n_axes)
        inv_freq = 1.0 / (max_period ** (torch.arange(0, axis_dim, 2).float() / axis_dim))
        self.register_buffer("inv_freq", inv_freq, persistent=False)

    def forward(self, ids: torch.Tensor) -> tp.Tuple[torch.Tensor, torch.Tensor]:
        """ids [L, n_axes] -> (cos, sin), each [L, head_dim] in interleaved-pair layout."""
        angles = ids.float()[..., None] * self.inv_freq          # [L, n_axes, axis_dim / 2]
        angles = angles.repeat_interleave(2, dim=-1).flatten(-2)  # [L, head_dim]
        return angles.cos(), angles.sin()

    @staticmethod
    def rotate(x: torch.Tensor, cos: torch.Tensor, sin: torch.Tensor) -> torch.Tensor:
        """Rotate adjacent channel pairs of x [B, H, L, head_dim]."""
        x_rot = torch.stack((-x[..., 1::2], x[..., 0::2]), dim=-1).reshape_as(x)
        return x * cos.to(x.dtype) + x_rot * sin.to(x.dtype)


class FeedForward(nn.Sequential):
    """Position-wise MLP: Linear -> GELU -> Linear."""

    def __init__(self, dim: int, mlp_ratio: float = 4.0):
        hidden = round(dim * mlp_ratio)
        super().__init__(nn.Linear(dim, hidden), nn.GELU(), nn.Linear(hidden, dim))

    @property
    def out_proj(self) -> nn.Linear:
        """The last linear layer (zero-initialised for residual branches)."""
        return self[2]


class JointAttention(nn.Module):
    """Self-attention over concatenated streams with QK-RMSNorm and FIS-RoPE.

    Args:
        dim: channel width C.
        num_heads: attention heads; `None` picks a head dim close to 64.
        zero_init: zero the output projection so the residual branch starts at 0.
    """

    def __init__(self, dim: int, num_heads: tp.Optional[int] = None, zero_init: bool = False):
        super().__init__()
        self.num_heads = num_heads or pick_num_heads(dim)
        self.head_dim = dim // self.num_heads
        self.qkv = nn.Linear(dim, 3 * dim)
        self.out = nn.Linear(dim, dim)
        self.q_norm = RMSNorm(self.head_dim)
        self.k_norm = RMSNorm(self.head_dim)
        self.rope = RotaryEmbedding(self.head_dim)
        if zero_init:
            nn.init.zeros_(self.out.weight)
            nn.init.zeros_(self.out.bias)

    def forward(self, x: torch.Tensor, ids: torch.Tensor) -> torch.Tensor:
        """x [B, L, C], ids [L, 2] -> [B, L, C]."""
        B, L, C = x.shape
        q, k, v = self.qkv(x).view(B, L, 3, self.num_heads, self.head_dim).permute(2, 0, 3, 1, 4)
        cos, sin = self.rope(ids)
        q = self.rope.rotate(self.q_norm(q), cos, sin)
        k = self.rope.rotate(self.k_norm(k), cos, sin)
        o = F.scaled_dot_product_attention(q, k, v)            # [B, H, L, head_dim]
        return self.out(o.transpose(1, 2).reshape(B, L, C))


class ResidualAttention(nn.Module):
    """Pre-norm residual joint attention over `n_streams` concatenated streams of `n_tokens` tokens."""

    def __init__(self, dim: int, n_streams: int, n_tokens: int,
                 num_heads: tp.Optional[int] = None, zero_init: bool = False):
        super().__init__()
        self.norm = nn.LayerNorm(dim)
        self.attn = JointAttention(dim, num_heads, zero_init=zero_init)
        self.register_buffer("ids", stream_position_ids(n_streams, n_tokens), persistent=False)
        # Number of batch rows attended at once during evaluation; None means all rows at once.
        # Set by `set_inference_chunk_sizes`; it only trades memory for a few more kernel launches.
        self._chunk_rows = None

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """x [B, n_streams * n_tokens, C] -> same shape."""
        chunk = self._chunk_rows
        if not self.training and not torch.is_grad_enabled() and chunk and x.shape[0] > chunk:
            # Rows of the leading axis are independent here (they are frequency rows or time
            # steps of an axial block), so slicing them changes nothing but the peak memory.
            out = torch.empty_like(x)
            for start in range(0, x.shape[0], chunk):
                xi = x[start:start + chunk]
                out[start:start + chunk] = self.attn(self.norm(xi), self.ids)
            out.add_(x)
            return out
        return x + self.attn(self.norm(x), self.ids)


class ResidualMLP(nn.Module):
    """Pre-norm residual position-wise MLP."""

    def __init__(self, dim: int, mlp_ratio: float = 4.0, zero_init: bool = False):
        super().__init__()
        self.norm = nn.LayerNorm(dim)
        self.mlp = FeedForward(dim, mlp_ratio)
        if zero_init:
            nn.init.zeros_(self.mlp.out_proj.weight)
            nn.init.zeros_(self.mlp.out_proj.bias)
        # Tokens processed at once during evaluation; None means all tokens at once.
        self._chunk_tokens = None

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """x [..., C] -> same shape."""
        chunk = self._chunk_tokens
        if not self.training and not torch.is_grad_enabled() and chunk:
            shape = x.shape
            flat = x.reshape(-1, shape[-1])
            if flat.shape[0] > chunk:
                out = torch.empty_like(flat)
                for start in range(0, flat.shape[0], chunk):
                    xi = flat[start:start + chunk]
                    out[start:start + chunk] = self.mlp(self.norm(xi))
                out.add_(flat)
                return out.view(shape)
        return x + self.mlp(self.norm(x))


def set_inference_chunk_sizes(module: nn.Module, attn_rows: tp.Optional[int] = None,
                              mlp_tokens: tp.Optional[int] = None) -> None:
    """Bound the temporary activations of evaluation forward passes.

    ``attn_rows`` caps how many batch rows one attention call sees; ``mlp_tokens`` caps how many
    tokens one feed-forward call sees. Both partitions are exact: every row/token is independent
    and the math is unchanged. ``None`` (or 0) disables the corresponding chunking. Training is
    never chunked.
    """
    for child in module.modules():
        if isinstance(child, ResidualAttention):
            child._chunk_rows = attn_rows
        elif isinstance(child, ResidualMLP):
            child._chunk_tokens = mlp_tokens
