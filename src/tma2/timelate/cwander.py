"""``ctl-x``: the standing time-late control with an explicit, smooth wander in the target's
course (and optionally its speed) inside the motion model (overnight research, 2026-12-09;
development only, nothing registered).

Real ships do not hold course between manoeuvres: they drift slowly (spec 049, spec 052 US1).
``ctl``'s arc model can describe a drift only as declared manoeuvres. Spec 052's ``ctl-w``
integrated an Ornstein–Uhlenbeck wander out of the bearings' covariance, linearised once along
a fixed reference track. Here the wander is part of each history's own track:

    course(t) = arc course(t) + Σ_k a_k B_k(t),   speed(t) = arc speed(t) (1 + Σ_k b_k B_k(t)),

with B_k cubic B-splines on knots every ``knot_s`` seconds and independent Gaussian priors
a_k ~ N(0, course_sd²), b_k ~ N(0, speed_sd²). The coefficients are linear-Gaussian once the
bearings are linearised **at each history's own track** (so the Jacobian follows the history's
range, unlike ``ctl-w``'s fixed reference), and they are integrated out exactly in that
linearisation: with J the whitened bearing Jacobian of α = (a / course_sd, b / speed_sd),

    min_α |r − J α|² + |α|²  =  rᵀ (I + J Jᵀ)⁻¹ r,

so ``retest._resid`` is swapped (spec 030's pattern, no registered file edited) for the
residual vector [r − J α*, α*], and every fit and Laplace evidence in ``ctl``'s search reads the
wander's marginal. The evidence also gains the wander's volume, −½ log det(I + JᵀJ), which
depends on the history's track and is added to ``log_evidence``'s total. With both sds zero the
context is not entered, so ``solve_ctl_x`` is ``carry.solve_ctl``.

The reported track is the declared history's arc track plus the wander's posterior mean (to
first order in position and velocity).
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any

import numpy as np

from . import retest, search
from .arc import arc_states
from .carry import solve_ctl
from .corr import MIN_SHARE, edited, effective, estimate
from .retest import Problem

_PLAIN = retest._resid
_PLAIN_EV = retest.log_evidence


@dataclass(frozen=True)
class Wander:
    course_sd_rad: float = 0.0  # per spline coefficient
    speed_sd: float = 0.0  # of the relative speed deviation, per coefficient
    knot_s: float = 3600.0
    logdet: bool = True  # add the wander volume to each history's evidence

    @property
    def off(self) -> bool:
        return self.course_sd_rad <= 0.0 and self.speed_sd <= 0.0


def bspline_basis(t: np.ndarray, knot_s: float) -> np.ndarray:
    """[N, K] cubic B-splines (uniform knots every ``knot_s``, covering [t0, t_end])."""
    t0, t1 = float(t[0]), float(t[-1])
    n_int = max(1, int(np.ceil((t1 - t0) / knot_s - 1e-9)))
    h = (t1 - t0) / n_int
    u = (t - t0) / h  # in [0, n_int]
    k = n_int + 3
    out = np.zeros((t.size, k))
    i = np.minimum(np.floor(u).astype(int), n_int - 1)
    f = u - i
    b0 = (1 - f) ** 3 / 6
    b1 = (3 * f**3 - 6 * f**2 + 4) / 6
    b2 = (-3 * f**3 + 3 * f**2 + 3 * f + 1) / 6
    b3 = f**3 / 6
    rows = np.arange(t.size)
    for j, b in enumerate((b0, b1, b2, b3)):
        out[rows, i + j] = b
    return out


def _cumint(t: np.ndarray, f: np.ndarray) -> np.ndarray:
    """Trapezoidal running integral of f [N, ...] over t, zero at t[0]."""
    dt = np.diff(t)
    inc = 0.5 * (f[1:] + f[:-1]) * dt.reshape((-1,) + (1,) * (f.ndim - 1))
    return np.concatenate([np.zeros((1,) + f.shape[1:]), np.cumsum(inc, axis=0)])


def jacobians(
    pb: Problem, states: np.ndarray, w: Wander
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(J [valid rows, K'] the whitened bearing Jacobian of α, dP [N, 2, K'] position, dV [N, 2,
    K'] velocity sensitivities of the track to α), along ``states`` [N, 4]."""
    t, ox, oy, _z, v, sigma = pb
    basis = bspline_basis(t, w.knot_s)
    vx, vy = states[:, 2], states[:, 3]
    cols_v = []
    if w.course_sd_rad > 0.0:  # d(vx, vy)/d(course) = (vy, −vx)
        cols_v.append(
            np.stack([vy[:, None] * basis, -vx[:, None] * basis], axis=1) * w.course_sd_rad
        )
    if w.speed_sd > 0.0:  # d(vx, vy)/d(relative speed) = (vx, vy)
        cols_v.append(np.stack([vx[:, None] * basis, vy[:, None] * basis], axis=1) * w.speed_sd)
    dv = np.concatenate(cols_v, axis=2)  # [N, 2, K']
    dp = _cumint(t, dv)
    dx, dy = states[:, 0] - ox, states[:, 1] - oy
    r2 = dx * dx + dy * dy
    jb = (dy[:, None] * dp[:, 0, :] - dx[:, None] * dp[:, 1, :]) / r2[:, None]  # d bearing / dα
    ok = v.astype(bool)
    return jb[ok] / float(sigma), dp, dv


def _marginal(
    pb: Problem, theta: np.ndarray, spans: np.ndarray, w: Wander
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    r = _PLAIN(pb, theta, spans)
    st = arc_states(theta, pb[0], spans)
    j, _dp, _dv = jacobians(pb, st, w)
    a = j.T @ j + np.eye(j.shape[1])
    alpha = np.linalg.solve(a, j.T @ r)
    return r, j, alpha


def resid(pb: Problem, theta: np.ndarray, spans: np.ndarray, w: Wander) -> np.ndarray:
    r, j, alpha = _marginal(pb, theta, spans, w)
    return np.concatenate([r - j @ alpha, alpha])


def logdet_extra(pb: Problem, theta: np.ndarray, spans: np.ndarray, w: Wander) -> float:
    st = arc_states(theta, pb[0], spans)
    j, _dp, _dv = jacobians(pb, st, w)
    _s, ld = np.linalg.slogdet(np.eye(j.shape[1]) + j.T @ j)
    return float(ld)


@contextmanager
def explicit(w: Wander) -> Iterator[None]:
    """Inside, every ``retest`` residual and evidence reads the wander's marginal."""

    def r(pb: Problem, theta: np.ndarray, spans: np.ndarray) -> np.ndarray:
        return resid(pb, theta, spans, w)

    def ev(pb: Problem, s: Any, kinds: np.ndarray, prior: Any) -> dict[str, float]:
        out = dict(_PLAIN_EV(pb, s, kinds, prior))
        out["wander"] = -0.5 * logdet_extra(pb, s.theta, s.spans, w) if w.logdet else 0.0
        out["total"] = float(out["total"] + out["wander"])
        return out

    retest._resid = r
    retest.log_evidence = ev
    setattr(search, "log_evidence", ev)  # noqa: B010 (not exported)
    try:
        yield
    finally:
        retest._resid = _PLAIN
        retest.log_evidence = _PLAIN_EV
        setattr(search, "log_evidence", _PLAIN_EV)  # noqa: B010


def control_problem(pb: Problem) -> Problem:
    pe, _n = edited(pb)
    share_e, tau_e = estimate(pe)
    return effective(pe, share_e, tau_e) if share_e >= MIN_SHARE else pe


def with_mean(px: Problem, states: np.ndarray, w: Wander) -> np.ndarray:
    """``states`` plus the wander's posterior mean (first order), linearised along ``states``."""
    t, ox, oy, z, v, sigma = px
    b = np.arctan2(states[:, 0] - ox, states[:, 1] - oy)
    r = (((z - b + np.pi) % (2 * np.pi) - np.pi)[v.astype(bool)]) / float(sigma)
    j, dp, dv = jacobians(px, states, w)
    alpha = np.linalg.solve(j.T @ j + np.eye(j.shape[1]), j.T @ r)
    out = states.copy()
    out[:, 0:2] += dp @ alpha
    out[:, 2:4] += dv @ alpha
    return out


def solve_ctl_x(
    pb: Problem,
    priors: dict[str, Any],
    c_states: np.ndarray,
    spc: np.ndarray,
    settings: dict[str, Any],
    w: Wander,
    mean: bool = True,
) -> tuple[np.ndarray, np.ndarray] | None:
    """``ctl`` with explicit wander. Returns (track [rows, 4], spans) like ``solve_ctl``."""
    if w.off:
        return solve_ctl(pb, priors, c_states, spc, settings)
    with explicit(w):
        out = solve_ctl(pb, priors, c_states, spc, settings)
    if out is None or not mean:
        return out
    states, spans = out
    return with_mean(control_problem(pb), states, w), spans
