"""Note 20, design A: a learned judge of the range function along fixed bearing lines.

Every track that lies on the same bearing lines from the same ownship reproduces the same
bearings: O(t) + r(t) e^{g(t)} u(t) for any function g. Bearings alone cannot choose g (the
ghost family, note 16, is g constant). The judge is a network that scores a candidate track
given the ownship's track; trained with a softmax over K candidates of one class (the truth and
K − 1 deformations of its range function), it learns which member of a bearing-equivalent class
looks like a real target's track. At test time the class is built around another system's track
(``ctl``'s declared track) and the judge picks within it.

Deformations g: a constant (ghosts, λ = e^c), a linear trend, smooth random functions (random
Fourier features over 5 to 60 minutes) and their sums, at amplitudes from 0.005 to 0.7.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import Any

import numpy as np
import torch
from torch import Tensor, nn

DT = 30.0  # s between points


@dataclass
class JudgeConfig:
    channels: int = 96
    blocks: int = 7  # dilations 1, 2, 4, ...
    kernel: int = 5
    k: int = 16  # candidates per class
    batch: int = 64  # classes per update
    lr: float = 1e-3
    updates: int = 20000
    weight_decay: float = 1e-4
    seed: int = 398
    small_share: float = 0.3  # share of deformations at small amplitude (precision)

    def to_json(self) -> dict[str, Any]:
        return asdict(self)


N_FEATURES = 9


def positions(own_v: Tensor, tgt_v: Tensor, offset: Tensor) -> tuple[Tensor, Tensor]:
    """Own and target positions [B, T, 2] from velocities [B, T-1, 2] (own starts at 0)."""
    z = torch.zeros_like(own_v[:, :1])
    own = torch.cat([z, torch.cumsum(own_v * DT, 1)], 1)
    tgt = torch.cat([z, torch.cumsum(tgt_v * DT, 1)], 1) + offset[:, None]
    return own, tgt


def deformations(b: int, k: int, t: int, gen: torch.Generator, small: float, device: Any) -> Tensor:
    """g [b, k, t]; g[:, 0] = 0 (the class's own track)."""
    tt = torch.linspace(-0.5, 0.5, t, device=device)
    n = b * (k - 1)

    def u(*shape: int) -> Tensor:
        return torch.rand(*shape, generator=gen, device=device)

    def nrm(*shape: int) -> Tensor:
        return torch.randn(*shape, generator=gen, device=device)

    amp = torch.exp(math.log(0.005) + (math.log(0.7) - math.log(0.005)) * u(n))
    amp = torch.where(u(n) < small, amp * 0.1, amp)
    kind = (u(n) * 4).long()  # 0 const, 1 const+trend, 2 smooth, 3 all
    c = nrm(n) * amp
    trend = nrm(n) * amp * (kind >= 1).float() * (kind != 2).float()
    # smooth: 8 random Fourier features, length scale 5 to 60 min over a 120-min window
    ls = torch.exp(math.log(5 / 120) + (math.log(60 / 120) - math.log(5 / 120)) * u(n))
    w = nrm(n, 8) / ls[:, None]
    ph = u(n, 8) * 2 * math.pi
    sm = (torch.cos(w[:, :, None] * tt[None, None] * 2 * math.pi + ph[:, :, None])).sum(1)
    sm = sm / math.sqrt(4.0) * amp[:, None] * (kind >= 2).float()[:, None]
    c = torch.where(kind == 2, torch.zeros_like(c), c)
    g = c[:, None] + trend[:, None] * tt[None] + sm
    return torch.cat([torch.zeros(b, 1, t, device=device), g.view(b, k - 1, t)], 1)


def features(own: Tensor, cand: Tensor, mask: Tensor) -> Tensor:
    """Per candidate, per step [B, K, T-1, F]: candidate velocity, speed, turn and speed change,
    ownship velocity and its change, all rotated so the ownship's mean course is
    north (rotation invariance by construction)."""
    ov = torch.diff(own, dim=1) / DT  # [B, T-1, 2]
    w = mask[:, 1:].float()[..., None]
    mv = (ov * w).sum(1) / w.sum(1).clamp_min(1)
    ang = torch.atan2(mv[:, 0], mv[:, 1])  # ownship's mean course
    cs, sn = torch.cos(ang), torch.sin(ang)

    def rot(v: Tensor) -> Tensor:  # rotate by -ang (x east, y north)
        x, y = v[..., 0], v[..., 1]
        c = cs.view(-1, *([1] * (v.dim() - 2)))
        s = sn.view(-1, *([1] * (v.dim() - 2)))
        return torch.stack([x * c - y * s, x * s + y * c], -1)

    cv = rot(torch.diff(cand, dim=2) / DT)  # [B, K, T-1, 2]
    ovr = rot(ov)[:, None].expand_as(cv)
    spd = cv.norm(dim=-1, keepdim=True)
    crs = torch.atan2(cv[..., 0], cv[..., 1])
    dcrs = torch.remainder(torch.diff(crs, dim=2, prepend=crs[..., :1]) + math.pi, 2 * math.pi)
    dcrs = (dcrs - math.pi)[..., None]
    dspd = torch.diff(spd, dim=2, prepend=spd[..., :1, :])
    dov = torch.diff(ovr, dim=2, prepend=ovr[..., :1, :])
    # No range or relative-position features: in the real-track engagements the ownship is
    # steered on the true target to keep it within 3 to 25 km, so range would leak the truth
    # through the ownship's behaviour; the judge reads kinematics only.
    f = torch.cat([cv / 10, spd / 10, dcrs / 0.1, dspd, ovr / 10, dov], -1)
    return f * w[:, None]


class Judge(nn.Module):
    def __init__(self, cfg: JudgeConfig) -> None:
        super().__init__()
        self.cfg = cfg
        c = cfg.channels
        self.inp = nn.Conv1d(N_FEATURES, c, 1)
        self.convs = nn.ModuleList(
            nn.Conv1d(c, c, cfg.kernel, dilation=2**i, padding=(cfg.kernel // 2) * 2**i)
            for i in range(cfg.blocks)
        )
        self.norms = nn.ModuleList(nn.GroupNorm(8, c) for _ in range(cfg.blocks))
        self.head = nn.Sequential(nn.Linear(2 * c, c), nn.SiLU(), nn.Linear(c, 1))

    def forward(self, f: Tensor, mask: Tensor) -> Tensor:
        """f [B, K, T-1, F], mask [B, T-1] -> energy [B, K] (higher: more like a real track)."""
        b, k, t, nf = f.shape
        x = self.inp(f.reshape(b * k, t, nf).transpose(1, 2))
        m = mask.float().repeat_interleave(k, 0)[:, None]
        for conv, norm in zip(self.convs, self.norms, strict=True):
            x = x + conv(torch.nn.functional.silu(norm(x))) * m
        mean = (x * m).sum(-1) / m.sum(-1).clamp_min(1)
        mx = (x + (m - 1) * 1e4).amax(-1)
        out: Tensor = self.head(torch.cat([mean, mx], -1)).view(b, k)
        return out


def batch_from(bank: dict[str, np.ndarray], idx: np.ndarray, device: Any) -> tuple[Tensor, ...]:
    own_v = torch.from_numpy(bank["own_v"][idx].astype(np.float32)).to(device)
    tgt_v = torch.from_numpy(bank["tgt_v"][idx].astype(np.float32)).to(device)
    off = torch.from_numpy(bank["offset"][idx]).to(device)
    pts = torch.from_numpy(bank["points"][idx].astype(np.int64)).to(device)
    own, tgt = positions(own_v, tgt_v, off)
    mask = torch.arange(own.shape[1], device=device)[None] < pts[:, None]
    return own, tgt, mask


def candidates(own: Tensor, tgt: Tensor, g: Tensor) -> Tensor:
    """Tracks on the same bearing lines: O + r e^g u. [B, K, T, 2]."""
    rel = tgt - own
    return own[:, None] + rel[:, None] * torch.exp(g)[..., None]


def class_loss(model: Judge, own: Tensor, tgt: Tensor, mask: Tensor, g: Tensor) -> Tensor:
    cand = candidates(own, tgt, g)
    e = model(features(own, cand, mask), mask[:, 1:])
    return nn.functional.cross_entropy(
        e, torch.zeros(e.shape[0], dtype=torch.long, device=e.device)
    )
