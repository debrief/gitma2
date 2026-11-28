"""Spec 040 E2: a linearised split scan (research note 14 §5.6), ported from the stand-alone
investigation's description; none of its code is imported.

On a window of bearings the constant-velocity target fit (four parameters, ownship's motion
subtracted) is linearised at its own solution. A velocity step at time k adds two columns, the
hinge max(t − k, 0) times the bearing's sensitivity to an east and a north displacement. The
statistic at k is the energy of the residuals in those two columns after the fit's own four are
projected out, over σ². Under white Gaussian errors of the stated sd each statistic is about
χ² with 2 degrees of freedom; the scan's maximum over k is what a threshold is set against.

It reads time, bearings, validity, the stated sd and ownship's track, and nothing else.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np

from tma2.references.classical import BearingData, solve_batch
from tma2.timelate.thin import edit_wild

STEP_S = 60.0  # spacing of candidate times
MARGIN_S = 300.0  # no candidate within this of either end of the window
TURN_RATE_RAD = np.deg2rad(2.0)  # a course change per row above this is a deliberate turn


@dataclass(frozen=True)
class Scan:
    stat: np.ndarray  # [C] the statistic at each candidate, in σ² units
    time_s: np.ndarray  # [C] candidate times
    bearings: int  # valid bearings used

    @property
    def maximum(self) -> float:
        return float(self.stat.max()) if self.stat.size else float("nan")

    @property
    def best_time_s(self) -> float:
        return float(self.time_s[int(np.argmax(self.stat))]) if self.stat.size else float("nan")


def ownship_turn_mask(course: np.ndarray, dt: float, after_s: float = 120.0) -> np.ndarray:
    """Rows during a deliberate ownship turn and for ``after_s`` after it (bearings lost there;
    owner, 2026-11-22). From ownship's recorded course only."""
    d = np.diff(np.asarray(course, dtype=np.float64), prepend=float(course[0]))
    turning = np.abs(np.arctan2(np.sin(d), np.cos(d))) > TURN_RATE_RAD
    out: np.ndarray = turning.copy()
    hold = int(round(after_s / dt))
    for i in np.flatnonzero(turning):
        out[i : i + hold + 1] = True
    return out


def window(d: BearingData, last: int, rows: int | None) -> BearingData:
    """The bearings on rows (last − rows, last] (all rows up to ``last`` when ``rows`` is None)."""
    a = 0 if rows is None else max(0, last + 1 - rows)
    return replace(
        d,
        t=d.t[a : last + 1],
        ox=d.ox[a : last + 1],
        oy=d.oy[a : last + 1],
        z=d.z[a : last + 1],
        valid=d.valid[a : last + 1],
    )


def scan(d: BearingData, edit: bool = False, drop: np.ndarray | None = None) -> Scan | None:
    """The scan over all of ``d``. ``edit``: wild bearings removed first (over 4 sd from a
    running median of nine). ``drop``: rows to treat as lost. None where there is no fit."""
    valid = np.asarray(d.valid) > 0
    if drop is not None:
        valid = valid & ~np.asarray(drop, dtype=bool)
    t = np.asarray(d.t, dtype=np.float64)
    z = np.asarray(d.z, dtype=np.float64)
    if edit:
        valid = edit_wild(t, z, valid, float(d.sigma))
    if int(valid.sum()) < 12:
        return None
    dd = replace(d, valid=valid.astype(np.uint8))
    sol = solve_batch(dd, dd.n)
    if sol is None or not np.isfinite(sol.theta).all():
        return None
    x0, y0, vx, vy = (float(v) for v in sol.theta)
    px = x0 + vx * t - d.ox
    py = y0 + vy * t - d.oy
    r2 = px * px + py * py
    if not (r2[valid] > 1.0).all():
        return None
    gx, gy = py / r2, -px / r2
    res = z - np.arctan2(px, py)
    res = np.arctan2(np.sin(res), np.cos(res))[valid]
    tv, gxv, gyv = t[valid], gx[valid], gy[valid]
    tc = tv - tv[0]  # centring keeps the four columns well conditioned
    q0, _ = np.linalg.qr(np.stack([gxv, gyv, tc * gxv, tc * gyv], axis=1))
    cands = np.arange(t[0] + MARGIN_S, t[-1] - MARGIN_S + 1e-9, STEP_S)
    if cands.size == 0:
        return None
    stats = np.zeros(cands.size)
    for i, k in enumerate(cands):
        h = np.maximum(tv - k, 0.0)
        a = np.stack([h * gxv, h * gyv], axis=1)
        a = a - q0 @ (q0.T @ a)
        if not (np.abs(a).max() > 0.0):
            continue
        qa, _ = np.linalg.qr(a)
        v = qa.T @ res
        stats[i] = float(v @ v) / float(d.sigma) ** 2
    return Scan(stats, cands, int(valid.sum()))
