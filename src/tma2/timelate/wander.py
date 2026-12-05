"""``ctl-w``: the standing time-late control with target wander integrated out (spec 052, US3).

Real targets wander. Their course and speed drift slowly between manoeuvres (spec 052 US1,
``experiments/20261205-wander-dev/``). ``ctl``'s arc model can only describe such a drift as
declared manoeuvres. ``ctl-w`` keeps all of ``ctl``: its unknowns, searches, priors and
declaration. Only the bearings' likelihood changes. The target's course carries an
Ornstein–Uhlenbeck deviation δc (sd σ_c, time constant T_c), and its speed a relative
deviation δv / v (sd σ_v, T_v), both scaled by an intensity k. Along a reference track, these
move the target by

    δp(t) = ∫₀ᵗ v̄ (δc n̂ + (δv / v) û) ds,

with û and n̂ the track's along-track and normal unit vectors. That shifts each bearing by
δb = (Δy δp_x − Δx δp_y) / R². The bearings' covariance becomes Σ = σ² I + B Bᵀ, with B the
low-rank factor of that map on a 30-s grid. Residuals are whitened by Σ^-½, and every fit and
evidence in the search reads the whitened residuals.

How the swap works:

- ``retest._resid`` is replaced, inside a context, by the whitened residual. This is spec 030's
  pattern (``cprior.carried_evidence``): no registered file is edited.
- ``arc.fit_arc`` keeps plain residuals. It only makes starts and seeds.
- Σ depends on the period and its reference track, not on the history, so log det Σ is the
  same for every history and cancels between them.
- With k = 0 the context is not entered, so ``solve_ctl_w`` is ``carry.solve_ctl``.
"""

from __future__ import annotations

import json
import math
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import numpy as np

from . import retest
from .arc import arc_states, fit_arc
from .carry import solve_ctl
from .corr import MIN_SHARE, edited, effective, estimate
from .retest import Problem
from .run import nominal_starts

GRID_S = 30.0
ENERGY = 0.999  # share of each kernel's trace kept in its low-rank factor
MIN_SV = 1e-6  # singular values of B / σ below this are dropped


@dataclass(frozen=True)
class WanderModel:
    course_sd_rad: float
    course_t_s: float
    speed_sd: float  # of δv / v
    speed_t_s: float
    k: float = 1.0

    @classmethod
    def from_bank(cls, path: str | Path = "real/wander/bank.json", k: float = 1.0) -> WanderModel:
        info = json.loads(Path(path).read_text())
        c, s = info["course_process"], info["speed_process"]
        return cls(float(c["sd_rad"]), float(c["T_s"]), float(s["sd"]), float(s["T_s"]), k)

    def as_dict(self) -> dict[str, float]:
        return asdict(self)


def _factor(sd: float, T: float, grid: np.ndarray) -> np.ndarray:
    """[m, r]: a low-rank square root of an OU kernel on ``grid`` (``ENERGY`` of its trace)."""
    d = np.abs(grid[:, None] - grid[None, :])
    lam, vec = np.linalg.eigh(sd * sd * np.exp(-d / T))
    lam, vec = lam[::-1], vec[:, ::-1]
    lam = np.maximum(lam, 0.0)
    r = int(np.searchsorted(np.cumsum(lam) / lam.sum(), ENERGY)) + 1
    out: np.ndarray = vec[:, :r] * np.sqrt(lam[:r])
    return out


def bearing_maps(pb: Problem, ref: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(W_c, W_s, grid): the linear maps from course deviations δc (rad) and relative speed
    deviations δv / v on the 30-s ``grid`` to the bearings of ``pb`` (valid rows, in order),
    along the reference track ``ref`` [rows, 4] (x, y, vx, vy at ``pb``'s times). Grid value j
    acts over [grid_j, grid_j + 30 s)."""
    t, ox, oy, _z, v, _sigma = pb
    valid = v.astype(bool)
    grid = np.arange(0.0, float(t[-1]) + 0.5 * GRID_S, GRID_S)
    gx = np.interp(grid, t, ref[:, 2])
    gy = np.interp(grid, t, ref[:, 3])
    vbar = np.hypot(gx, gy)
    cbar = np.arctan2(gx, gy)
    tv = t[valid]
    dx = ref[valid, 0] - ox[valid]
    dy = ref[valid, 1] - oy[valid]
    r2 = dx * dx + dy * dy
    a = np.clip(tv[:, None] - grid[None, :], 0.0, GRID_S)  # time each grid cell has acted
    common = a * vbar[None, :] / r2[:, None]
    wc = common * (dy[:, None] * np.cos(cbar)[None, :] + dx[:, None] * np.sin(cbar)[None, :])
    ws = common * (dy[:, None] * np.sin(cbar)[None, :] - dx[:, None] * np.cos(cbar)[None, :])
    return wc, ws, grid


def bearing_factor(pb: Problem, ref: np.ndarray, model: WanderModel) -> np.ndarray:
    """[valid rows, r]: B with Σ_w = B Bᵀ for the bearings of ``pb``."""
    wc, ws, grid = bearing_maps(pb, ref)
    fc = _factor(model.course_sd_rad, model.course_t_s, grid)
    fs = _factor(model.speed_sd, model.speed_t_s, grid)
    out: np.ndarray = model.k * np.concatenate([wc @ fc, ws @ fs], axis=1)
    return out


@dataclass
class Whitener:
    """Σ^-½ for Σ = σ² I + B Bᵀ, applied to residuals already divided by σ."""

    q: np.ndarray  # [n, r] orthonormal
    shrink: np.ndarray  # [r]: 1 − (1 + s²)^-½
    sv: np.ndarray  # [r]: s, the singular values of B / σ
    n: int

    @classmethod
    def of(cls, b: np.ndarray, sigma: float) -> Whitener:
        q, s, _vt = np.linalg.svd(b / sigma, full_matrices=False)
        keep = s > MIN_SV
        q, s = q[:, keep], s[keep]
        return cls(q, 1.0 - 1.0 / np.sqrt(1.0 + s * s), s, b.shape[0])

    def __call__(self, u: np.ndarray) -> np.ndarray:
        if u.shape[0] != self.n:
            raise ValueError(f"whitener for {self.n} bearings applied to {u.shape[0]}")
        out: np.ndarray = u - self.q @ (self.shrink * (self.q.T @ u))
        return out

    def logdet(self, sigma: float) -> float:
        """log det Σ: the same for every history, so it cancels between them."""
        return float(2 * self.n * math.log(sigma) + np.sum(np.log1p(self.sv * self.sv)))


_PLAIN = retest._resid


@contextmanager
def whitened(w: Whitener) -> Iterator[None]:
    """Inside, every ``retest`` residual is whitened by ``w``."""

    def resid(pb: Problem, theta: np.ndarray, spans: np.ndarray) -> np.ndarray:
        return w(_PLAIN(pb, theta, spans))

    retest._resid = resid
    try:
        yield
    finally:
        retest._resid = _PLAIN


def control_problem(pb: Problem) -> Problem:
    """The problem ``ctl`` searches on (``carry.solve_ctl``'s first lines)."""
    pe, _n = edited(pb)
    share_e, tau_e = estimate(pe)
    return effective(pe, share_e, tau_e) if share_e >= MIN_SHARE else pe


def reference_track(px: Problem, c_states: np.ndarray) -> np.ndarray:
    """C″'s track where it is finite; elsewhere ``ctl``'s own start from nothing (the best of
    its nominal starts, no manoeuvre)."""
    t, ox, oy, z, v, sigma = px
    none = np.zeros((0, 2))
    best = None
    for q0 in nominal_starts(px):
        f = fit_arc(t, ox, oy, z, v, sigma, none, q0)
        if best is None or f.cost < best.cost:
            best = f
    assert best is not None
    ref = arc_states(best.theta, t, none)
    if c_states.shape == ref.shape:
        ok = np.isfinite(c_states).all(axis=1)
        ref[ok] = c_states[ok]
    return ref


def solve_ctl_w(
    pb: Problem,
    priors: dict[str, Any],
    c_states: np.ndarray,
    spc: np.ndarray,
    settings: dict[str, Any],
    model: WanderModel,
) -> tuple[tuple[np.ndarray, np.ndarray] | None, dict[str, Any]]:
    """``ctl`` with wander integrated out of the bearings' likelihood. Returns
    ``carry.solve_ctl``'s answer and a note (rank, log det Σ, the reference's source)."""
    if model.k == 0.0:
        return solve_ctl(pb, priors, c_states, spc, settings), {"k": 0.0}
    px = control_problem(pb)
    ref = reference_track(px, c_states)
    b = bearing_factor(px, ref, model)
    w = Whitener.of(b, float(px[5]))
    note = {
        "k": model.k,
        "rank": int(w.sv.size),
        "largest_sv": float(w.sv.max(initial=0.0)),
        "logdet_extra": float(np.sum(np.log1p(w.sv * w.sv))),
        "ref_from_c2_rows": int(np.isfinite(c_states).all(axis=1).sum())
        if c_states.shape == ref.shape
        else 0,
    }
    with whitened(w):
        out = solve_ctl(pb, priors, c_states, spc, settings)
    return out, note
