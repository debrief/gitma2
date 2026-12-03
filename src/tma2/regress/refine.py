"""Geometry in the loop (spec 050): what a track estimate implies, set beside the bearings.

The whole-period model of spec 016 answers in one pass. With ``passes`` > 1 it is then shown,
for its current estimate, how that estimate disagrees with the measured bearings, corrects it
and repeats (``model.Regressor.forward_passes``). This module computes what it is shown, in
float32 torch, from the model's own input features: nothing of the target is read.

A token states ln(range ÷ 10 km) and the target's velocity ÷ 10 m/s at its last existing row,
in the frame of ``regress.frame``. From that state:

- the target's position is the stated range along an *anchor* bearing: a robust local line
  through the measured bearings within ``HALF`` rows of the row, read at the row (one bearing
  carries its whole error across the range);
- carried in a straight line at the stated velocity to the rows of the token ``k`` tokens away
  (``LAGS``, and the token itself), it implies a bearing at each of those rows. The feature is
  the mean over the token's valid rows of (implied − measured bearing) ÷ the stated sd, through
  asinh; with it the share of valid rows, the log ratio of the carried range to the range the
  other token states, and whether the other token exists.

On a held course a correct state leaves residuals of pure noise at every lag, and a range
wrong by a factor leaves a residual that grows with ownship's own change of velocity between
the two tokens (the classical observability argument, and note 16's ghost relation). Across a
target manoeuvre the residual is large, which is information too.

Units: positions ÷ 10 km, velocities ÷ 10 m/s, so one second at unit velocity is 1e-3.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import torch
from torch import Tensor

from .frame import D_UNIT, DEG, L_UNIT, V_UNIT

LAGS = (-64, -16, -4, -1, 1, 4, 16, 64)  # tokens
HALF = 15  # rows either side of a token's last row in its anchor's line
PER_LAG = 4
N_GEOMETRY = 3 + PER_LAG * len(LAGS)  # own-token residual, its share, the anchor's share; lags
N_STATE = 6  # the previous mean and log-variance
N_REFINE = N_GEOMETRY + N_STATE
SECOND = V_UNIT / L_UNIT  # displacement (÷ 10 km) per second at unit velocity


@dataclass
class Geometry:
    """Per batch, fixed over the passes. T tokens of P rows."""

    own_rows: Tensor  # [B, T, P, 2] ownship position at each row
    sin_rows: Tensor  # [B, T, P] measured bearing (zero where invalid)
    cos_rows: Tensor
    valid_rows: Tensor  # [B, T, P] float
    own_last: Tensor  # [B, T, 2] ownship at the token's last existing row
    last: Tensor  # [B, T] that row's index (float)
    anchor: Tensor  # [B, T, 2] (sin, cos) of the anchor bearing
    anchor_share: Tensor  # [B, T] share of the line's rows that were used
    exists: Tensor  # [B, T] float
    sigma: Tensor  # [B] stated bearing sd, rad
    dt: Tensor  # [B] s


def _line(delta: Tensor, x: Tensor, w: Tensor) -> tuple[Tensor, Tensor]:
    """Weighted line through (x, delta): (value at x = 0, slope); the weighted mean where the
    line is not determined, 0 with no weight."""
    n = w.sum(-1)
    sx, sxx = (w * x).sum(-1), (w * x * x).sum(-1)
    sy, sxy = (w * delta).sum(-1), (w * x * delta).sum(-1)
    det = n * sxx - sx * sx
    ok = det > 1e-6 * (1.0 + sxx * n)
    safe = torch.where(ok, det, torch.ones_like(det))
    mean = sy / n.clamp_min(1.0)
    a = torch.where(ok, (sxx * sy - sx * sxy) / safe, mean)
    b = torch.where(ok, (n * sxy - sx * sy) / safe, torch.zeros_like(det))
    return a, b


def prepare(f: Tensor, mask: Tensor, patch: int) -> Geometry:
    """``f`` [B, R, F ≥ 7] the model's features, ``mask`` [B, R] rows that exist."""
    f = f.float()
    b, r, _ = f.shape
    t = r // patch
    m = mask.float()
    own = torch.cumsum(f[..., 2:4] * (D_UNIT / L_UNIT), dim=1)  # [B, R, 2]
    sin_b, cos_b, valid = f[..., 0], f[..., 1], (f[..., 4] > 0.5).float() * m
    rows = m.sum(1)  # [B]
    start = torch.arange(t, device=f.device) * patch
    last = torch.minimum(
        (start + patch - 1)[None, :].expand(b, t), (rows[:, None] - 1).clamp_min(0)
    ).long()
    exists = m[:, start]
    sigma = torch.exp(f[:, 0, 5]) * DEG
    dt = f[..., 6].amax(dim=1) * 10.0
    # the anchor: a line through the bearings near the token's last row, read at that row
    off = torch.arange(-HALF, HALF + 1, device=f.device)
    idx = last[:, :, None] + off[None, None, :]
    inside = ((idx >= 0) & (idx < r)).float()
    idx = idx.clamp(0, r - 1)
    take = torch.arange(b, device=f.device)[:, None, None]
    s, c, w = sin_b[take, idx], cos_b[take, idx], valid[take, idx] * inside
    s0, c0 = (s * w).sum(-1), (c * w).sum(-1)
    norm = torch.sqrt(s0 * s0 + c0 * c0).clamp_min(1e-9)
    s0, c0 = s0 / norm, c0 / norm
    sr, cr = s0[..., None], c0[..., None]
    delta = torch.atan2(s * cr - c * sr, c * cr + s * sr)
    x = off.float()[None, None, :].expand_as(delta)
    a, slope = _line(delta, x, w)
    keep = w * ((delta - a[..., None] - slope[..., None] * x).abs() < 3.0 * sigma[:, None, None])
    enough = keep.sum(-1) >= 3
    a2, _ = _line(delta, x, keep)
    a = torch.where(enough, a2, a)
    share = torch.where(enough, keep.sum(-1), w.sum(-1)) / float(2 * HALF + 1)
    anchor = torch.stack(
        [s0 * torch.cos(a) + c0 * torch.sin(a), c0 * torch.cos(a) - s0 * torch.sin(a)], dim=-1
    )
    return Geometry(
        own.reshape(b, t, patch, 2),
        sin_b.reshape(b, t, patch),
        cos_b.reshape(b, t, patch),
        valid.reshape(b, t, patch),
        own[torch.arange(b, device=f.device)[:, None], last],
        last.float(),
        anchor,
        share * exists,
        exists,
        sigma,
        dt,
    )


def features(g: Geometry, mean: Tensor) -> Tensor:
    """[B, T, N_GEOMETRY] for the estimate ``mean`` [B, T, 3] (float32; not differentiated by
    the caller, which passes it detached)."""
    mean = mean.float()
    b, t, patch = g.valid_rows.shape
    dev = mean.device
    rng = torch.exp(mean[..., 0].clamp(-9.0, 5.0))
    pos = g.own_last + rng[..., None] * g.anchor  # [B, T, 2]
    vel = mean[..., 1:3]
    row = (torch.arange(t, device=dev)[:, None] * patch + torch.arange(patch, device=dev)).float()
    sig = g.sigma[:, None]
    sec = (g.dt * SECOND)[:, None]
    cols: list[Tensor] = []
    tok = torch.arange(t, device=dev)
    for k in (0, *LAGS):
        j = tok + k
        there = ((j >= 0) & (j < t)).float()[None, :]
        j = j.clamp(0, t - 1)
        w = g.valid_rows[:, j] * there[..., None] * g.exists[:, :, None]
        steps = row[j][None, :, :] - g.last[:, :, None]  # rows from the state's row
        q = pos[:, :, None, :] + vel[:, :, None, :] * (steps * sec[:, :, None])[..., None]
        d = q - g.own_rows[:, j]
        sb, cb = g.sin_rows[:, j], g.cos_rows[:, j]
        e = torch.atan2(d[..., 0] * cb - d[..., 1] * sb, d[..., 0] * sb + d[..., 1] * cb)
        n = w.sum(-1)
        res = (e * w).sum(-1) / n.clamp_min(1.0) / sig
        cols += [torch.asinh(res), n / patch]
        if k == 0:
            cols.append(g.anchor_share)
            continue
        other = there * g.exists[:, j] * g.exists
        ql = pos + vel * ((g.last[:, j] - g.last) * sec)[..., None]
        dl = ql - g.own_last[:, j]
        carried = 0.5 * torch.log((dl * dl).sum(-1).clamp_min(1e-12))
        cols += [(carried - mean[:, j, 0]).clamp(-3.0, 3.0) * other, other]
    return torch.stack(cols, dim=-1) * g.exists[..., None]


def refine_inputs(g: Geometry | None, mean: Tensor, logvar: Tensor) -> Tensor:
    """[B, T, N_REFINE]: the geometry of the estimate (zeros for the model without geometry,
    ``g`` None) and the estimate itself."""
    mean, logvar = mean.float(), logvar.float()
    if g is None:
        geo = mean.new_zeros(*mean.shape[:2], N_GEOMETRY)
    else:
        geo = features(g, mean)
    return torch.cat([geo, mean.clamp(-9.0, 9.0), logvar / 4.0], dim=-1)


def expected_noise_sd(patch: int) -> float:
    """The sd of a lag feature for a perfect state and all rows valid, before asinh: the mean
    of ``patch`` independent bearing errors in units of their sd (the anchor's own error adds
    to it at short lags)."""
    return 1.0 / math.sqrt(patch)
