"""Prior version 4's evidence (spec 042): each non-Gaussian prior factor integrated, not paired.

Version 3 (spec 015) gave every prior factor without a Gaussian residual a Laplace volume equal
to the reciprocal of its density at the fit, so density × volume = 1. Spec 015's panel found
where that fails, which is where invented manoeuvres sit:

* at the edges of a soft-uniform support the shoulder's residual adds curvature the stand-in
  does not know about (density × volume 0.80 just inside, 0.08 just outside);
* at the solver's duration limits (10 s, 900 s) the prior mass inside the box can be far below
  1 (0.03 for a 1.7° turn) while Laplace credits 1.

Version 4 treats the bearings, the state's prior and the interior legs as before (a Gaussian
expansion at the fit) and integrates each manoeuvre's own factor, and the first leg's, by
quadrature against that Gaussian's marginal, restricted to the solver's box:

    log Z = −cost/2 + log p_nonblock(x0) + Gaussian(H, g) + Σ_blocks log E_N[F_b / q_b]

``F_b`` is the block's exact prior density (size, sign, duration given size; a combined
manoeuvre's duration is the longer of the turn's and the speed change's, as the generator draws
it; a speed change's sign follows the generator's rule for staying inside the speed range).
``q_b`` is a Gaussian reference added to the expansion so that it is proper where the bearings
leave a direction open, and divided out again inside the integral; the result does not depend
on it beyond quadrature error (tested).

Blocks are integrated one at a time against their own marginal; ``oracle_log_evidence``
integrates every block jointly and is the test of that factorisation.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import Any

import numpy as np

from .arc import MAX_SPEED_CHANGE, MAX_TURN
from .retest import (
    MAX_DURATION,
    MIN_DURATION,
    Problem,
    Structure,
    _jacobian,
    _pack,
    _resid,
    _unpack,
)

LOG_2PI = math.log(2.0 * math.pi)
SQRT_2PI = math.sqrt(2.0 * math.pi)
N_GRID = {1: 401, 2: 121, 3: 41}  # quadrature points per dimension, by block dimension
SPREAD = 8.0  # marginal sds either side of the mode and of the fit covered by the grid


# ---------------------------------------------------------------------------------------------
# Soft uniforms (prior.log_soft_uniform, vectorised) and their CDF.


def _su_log(x: np.ndarray, lo: float, hi: float) -> np.ndarray:
    s = (hi - lo) / 10.0
    norm = (hi - lo) + s * SQRT_2PI
    d = np.maximum(np.maximum(lo - x, x - hi), 0.0)
    out: np.ndarray = -0.5 * (d / s) ** 2 - math.log(norm)
    return out


def _su_pdf(x: np.ndarray, lo: float, hi: float) -> np.ndarray:
    return np.exp(_su_log(x, lo, hi))


_ERFC = np.vectorize(math.erfc, otypes=[np.float64])


def _phi(x: np.ndarray) -> np.ndarray:
    """The standard normal CDF, elementwise."""
    out: np.ndarray = 0.5 * _ERFC(-np.asarray(x, dtype=np.float64) / math.sqrt(2.0))
    return out


def _su_cdf(x: np.ndarray, lo: float, hi: float) -> np.ndarray:
    s = (hi - lo) / 10.0
    w = hi - lo
    norm = w + s * SQRT_2PI
    tail = s * SQRT_2PI
    below = tail * _phi((x - lo) / s)
    inside = 0.5 * tail + (x - lo)
    above = 0.5 * tail + w + tail * (_phi((x - hi) / s) - 0.5)
    out: np.ndarray = np.where(x < lo, below, np.where(x > hi, above, inside)) / norm
    return out


def _inside(v: np.ndarray, lo: float, hi: float) -> np.ndarray:
    """A soft indicator of v in [lo, hi]: 1 inside, the shoulder outside."""
    s = (hi - lo) / 10.0
    d = np.maximum(np.maximum(lo - v, v - hi), 0.0)
    out: np.ndarray = np.exp(-0.5 * (d / s) ** 2)
    return out


# ---------------------------------------------------------------------------------------------
# The leg's survival and tail.


def leg_sf(p: Any, g: float) -> float:
    from .prior import _leg_sf

    return _leg_sf(p, g)


def leg_tail(p: Any, g: float) -> float:
    """∫_g^∞ P(leg > u) du: closed form under the "tail" repair, else version 3's."""
    from .prior import _leg_tail

    return _leg_tail(p, g)


# ---------------------------------------------------------------------------------------------
# A manoeuvre's factor: density of (|turn|, |speed change|, duration) with its sign and kind.


def _weight(p: Any, has_c: bool, has_v: bool) -> float:
    return float(p.w_both if has_c and has_v else (p.w_course if has_c else p.w_speed))


def log_factor(
    p: Any,
    has_c: bool,
    has_v: bool,
    a: np.ndarray,
    b: np.ndarray,
    d: np.ndarray,
    v_before: float,
    sign_v: float,
) -> np.ndarray:
    """log F(a, b, d): ``a`` |turn| (ignored without a turn), ``b`` |speed change| (ignored
    without one), ``d`` the duration; the turn's sign has probability ½, the speed change's
    follows the generator (the drawn sign unless it would leave the speed range, then the
    other; neither: the change becomes a turn, mass not counted here)."""
    out = np.full(np.broadcast(a, b, d).shape, math.log(_weight(p, has_c, has_v)))
    d = np.maximum(d, 1e-9)
    if has_c:
        aa = np.maximum(a, 1e-12)
        out = out + math.log(0.5) + _su_log(aa, *p.angle)
        f1 = _su_pdf(aa / d, *p.turn_rate) * aa / (d * d)
        big1 = 1.0 - _su_cdf(aa / d, *p.turn_rate)  # P(turn's duration ≤ d)
    if has_v:
        bb = np.maximum(b, 1e-12)
        lo, hi = p.speed
        if "speed" in p.repairs:
            ins_same = _inside(v_before + sign_v * bb, lo, hi)
            ins_other = _inside(v_before - sign_v * bb, lo, hi)
            p_sign = 0.5 * ins_same * (2.0 - ins_other)
        else:  # version 3: sign ½; the speed after the change is a residual in the expansion
            p_sign = np.full(bb.shape, 0.5)
        out = out + np.log(np.maximum(p_sign, 1e-300)) + _su_log(bb, *p.dv)
        f2 = _su_pdf(bb / d, *p.acc) * bb / (d * d)
        big2 = 1.0 - _su_cdf(bb / d, *p.acc)
    if has_c and has_v and "both" in p.repairs:
        dens = f1 * big2 + big1 * f2  # density of max(turn's duration, speed change's)
    elif has_c:  # a turn (version 3 gave a combined manoeuvre its turn's duration law too)
        dens = f1
    else:
        dens = f2
    out = out + np.log(np.maximum(dens, 1e-300))
    result: np.ndarray = out
    return result


# ---------------------------------------------------------------------------------------------
# Residuals: the Gaussian parts kept in the expansion.


def _rest_residuals(p: Any, theta: np.ndarray, spans: np.ndarray, kinds: np.ndarray) -> np.ndarray:
    """The Gaussian rows kept in the expansion: the initial speed's shoulder, the interior
    legs and, without the "speed" repair, the speed after each change (version 3's rows; the
    manoeuvres' own factors are integrated instead)."""
    from .prior import _leg_shoulder, _shoulder, short_leg_residuals

    m = spans.shape[0]
    out = [_shoulder(float(theta[3]), *p.speed)]
    if "speed" not in p.repairs:
        speed = float(theta[3])
        for i in range(m):
            if kinds[i, 1]:
                speed += float(theta[5 + 2 * i])
            out.append(_shoulder(speed, *p.speed) if kinds[i, 1] else 0.0)
    zmin = (p.leg_min - p.leg_mean) / p.leg_sd
    for i in range(m - 1):
        g = float(spans[i + 1, 0] - spans[i, 1])
        if "short" in p.repairs:
            out += short_leg_residuals(p, g)
        elif g >= p.leg_min:
            out.append((g - p.leg_mean) / p.leg_sd)
        else:
            out.append(-math.sqrt(zmin * zmin + ((p.leg_min - g) / _leg_shoulder(p)) ** 2))
    return np.array(out, dtype=np.float64)


def _nonblock_log_prior(
    p: Any,
    theta: np.ndarray,
    spans: np.ndarray,
    kinds: np.ndarray,
    t_end: float,
    range0: float,
) -> float:
    """The prior's factors that are not integrated by quadrature, at the fit: position and
    course, the initial speed, the interior legs' densities and the last leg's survival (a
    probability, no volume); without the "speed" repair, version 3's term for the speed after
    each change. With no manoeuvre, the probability of none in the period."""
    from .prior import QUIET, _leg_pdf, _log_position, log_soft_uniform

    m = spans.shape[0]
    out = _log_position(p, range0) + log_soft_uniform(float(theta[3]), *p.speed)
    if "speed" not in p.repairs:
        speed, mid = float(theta[3]), 0.5 * (p.speed[0] + p.speed[1])
        for i in range(m):
            if kinds[i, 1]:
                speed += float(theta[5 + 2 * i])
                out += log_soft_uniform(speed, *p.speed) - log_soft_uniform(mid, *p.speed)
    if m == 0:
        return out + _legs_none(p, t_end)
    for i in range(m - 1):
        out += _leg_pdf(p, float(spans[i + 1, 0] - spans[i, 1]))
    out += math.log(max(leg_sf(p, t_end - float(spans[-1, 1])), 1e-300))
    if p.kind == "mix":
        out += math.log(1.0 - QUIET)
    return out


def _legs_none(p: Any, t_end: float) -> float:
    """log P(no manoeuvre in a period of t_end), the history's whole leg term."""
    from .prior import QUIET, log_leg_tail_closed

    if "tail" in p.repairs:
        legs = log_leg_tail_closed(p, t_end) - math.log(leg_tail(p, 0.0))
    else:
        legs = math.log(max(leg_tail(p, t_end) / leg_tail(p, 0.0), 1e-300))
    if p.kind == "mix":
        legs = math.log(QUIET + (1.0 - QUIET) * math.exp(legs))
    return legs


# ---------------------------------------------------------------------------------------------
# Blocks and the Gaussian expansion.


def _blocks(m: int, kinds: np.ndarray) -> list[tuple[str, int, list[int]]]:
    """(kind, manoeuvre, positions in the packed vector) for each integrated block."""
    out: list[tuple[str, int, list[int]]] = []
    if m:
        out.append(("start", 0, [4 + 2 * m]))
    for i in range(m):
        pos = []
        if kinds[i, 0]:
            pos.append(4 + 2 * i)
        if kinds[i, 1]:
            pos.append(5 + 2 * i)
        pos.append(4 + 3 * m + i)
        out.append(("manoeuvre", i, pos))
    return out


def _reference_precision(
    p: Any, pos: int, m: int, x: np.ndarray, kinds: np.ndarray, range0: float, t_end: float
) -> float:
    """q's precision at a packed position: version 3's stand-in, floored at the solver box's
    own scale so the expansion is proper."""
    from .prior import open_precision

    theta, spans = _unpack(x, m)
    p3 = _as_v3(p)
    v3 = open_precision(p3, theta, spans, kinds, range0, t_end)
    two_pi = 2.0 * math.pi
    if 4 <= pos < 4 + 2 * m:
        box = MAX_TURN if (pos - 4) % 2 == 0 else MAX_SPEED_CHANGE
    elif pos < 4 + 3 * m:
        box = max(t_end, 1.0)
    else:
        box = MAX_DURATION - MIN_DURATION
    return max(float(v3[pos]), two_pi / box**2)


def _as_v3(p: Any) -> Any:
    from dataclasses import replace

    return replace(p, version=3)


def _expansion(
    pb: Problem, s: Structure, kinds: np.ndarray, prior: Any
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, dict[int, float], float]:
    """x0, the active positions, H, g, the constant part, q's precisions and range0."""
    t, ox, oy, *_ = pb
    m = s.spans.shape[0]
    t_end = float(t[-1])
    x = _pack(s.theta, s.spans)
    mask = np.ones(x.size, dtype=bool)
    mask[4 : 4 + 2 * m] = kinds.reshape(-1)
    idx = np.flatnonzero(mask)

    def f(y: np.ndarray) -> np.ndarray:
        th, sp = _unpack(y, m)
        return np.concatenate([_resid(pb, th, sp), _rest_residuals(prior, th, sp, kinds)])

    r = f(x)
    jac = _jacobian(f, x, r, idx, m)
    range0 = float(np.hypot(s.theta[0] - ox[0], s.theta[1] - oy[0]))
    # non-block stand-ins (position, course, speed): version 3's, as before
    from .prior import open_precision

    v3 = open_precision(_as_v3(prior), s.theta, s.spans, kinds, range0, t_end)
    diag = np.zeros(x.size)
    diag[:4] = v3[:4]
    q: dict[int, float] = {}
    for _kind, _i, pos in _blocks(m, kinds):
        for ps in pos:
            q[ps] = _reference_precision(prior, ps, m, x, kinds, range0, t_end)
            diag[ps] = q[ps]
    h = jac.T @ jac + np.diag(diag[idx])
    g = jac.T @ r
    return x, idx, h, g, r, q, range0


def _gauss_const(h: np.ndarray, g: np.ndarray) -> tuple[float, np.ndarray]:
    sign, logdet = np.linalg.slogdet(h)
    if sign <= 0:
        return -math.inf, np.full_like(g, np.nan)
    cov = np.linalg.inv(h)
    return 0.5 * h.shape[0] * LOG_2PI - 0.5 * logdet + 0.5 * float(g @ cov @ g), cov


# ---------------------------------------------------------------------------------------------
# Quadrature.


def _box(pos: int, m: int, t_end: float) -> tuple[float, float]:
    """The solver's bounds on a packed position, as magnitudes for changes."""
    if 4 <= pos < 4 + 2 * m:
        return (0.0, MAX_TURN) if (pos - 4) % 2 == 0 else (0.0, MAX_SPEED_CHANGE)
    if pos < 4 + 3 * m:
        return 0.0, t_end
    return MIN_DURATION, MAX_DURATION


def _axis(lo: float, hi: float, centre: list[float], sd: float, n: int) -> np.ndarray:
    a = max(lo, min(centre) - SPREAD * sd)
    b = min(hi, max(centre) + SPREAD * sd)
    if b <= a:
        b = min(hi, a + 1e-9) if a < hi else a
        a = b - 1e-9
    return np.linspace(a, b, n)


def _trapz_weights(u: np.ndarray) -> np.ndarray:
    """Quadrature weights on an evenly spaced axis: Simpson's for an odd number of points,
    else the trapezoid's."""
    n = u.size
    h = float(u[1] - u[0]) if n > 1 else 1.0
    if n >= 3 and n % 2 == 1:
        w = np.full(n, 2.0)
        w[1::2] = 4.0
        w[0] = w[-1] = 1.0
        return np.abs(w * h / 3.0) + 1e-300
    w = np.full(n, abs(h))
    w[0] = w[-1] = 0.5 * abs(h)
    return w + 1e-300


def _block_log_factor(
    prior: Any,
    kind: str,
    i: int,
    pos: list[int],
    x0: np.ndarray,
    m: int,
    kinds: np.ndarray,
    grids: Sequence[np.ndarray],
) -> np.ndarray:
    """log F on a grid of signed packed values (magnitudes for the changes)."""
    if kind == "start":
        s = grids[0]
        mean_leg = leg_tail(prior, 0.0)
        sf = np.array([leg_sf(prior, float(u)) for u in s.reshape(-1)]).reshape(s.shape)
        out: np.ndarray = np.log(np.maximum(sf, 1e-300)) - math.log(mean_leg)
        return out
    theta, _spans = _unpack(x0, m)
    has_c, has_v = bool(kinds[i, 0]), bool(kinds[i, 1])
    k = 0
    a = b = np.zeros(1)
    if has_c:
        a = np.abs(grids[k])
        k += 1
    if has_v:
        b = np.abs(grids[k])
        k += 1
    d = grids[k]
    v_before = float(theta[3] + np.sum(theta[5 : 5 + 2 * i : 2]))
    sign_v = 1.0 if float(theta[5 + 2 * i]) >= 0.0 else -1.0
    return log_factor(prior, has_c, has_v, a, b, d, v_before, sign_v)


def _block_integral(
    prior: Any,
    kind: str,
    i: int,
    pos: list[int],
    x0: np.ndarray,
    m: int,
    kinds: np.ndarray,
    mu: np.ndarray,
    cov: np.ndarray,
    q: dict[int, float],
    t_end: float,
    n: int | None = None,
) -> float:
    """log ∫_box F(y) / q(y) N(y; mu, cov) dy for one block (signed coordinates on the side of
    the fit's sign)."""
    dim = len(pos)
    n = n or N_GRID[dim]
    axes = []
    for k, ps in enumerate(pos):
        lo, hi = _box(ps, m, t_end)
        sgn = 1.0
        if 4 <= ps < 4 + 2 * m:
            sgn = 1.0 if x0[ps] >= 0.0 else -1.0
        sd = math.sqrt(max(cov[k, k], 1e-300))
        c = [sgn * float(mu[k]), sgn * float(x0[ps])]
        u = _axis(lo, hi, c, sd, n)
        axes.append(sgn * u)
    mesh = np.meshgrid(*axes, indexing="ij")
    lf = _block_log_factor(prior, kind, i, pos, x0, m, kinds, mesh)
    dev = np.stack([mesh[k] - x0[ps] for k, ps in enumerate(pos)], axis=-1)
    lq = -0.5 * sum(q[ps] * dev[..., k] ** 2 for k, ps in enumerate(pos))
    dm = np.stack([mesh[k] - mu[k] for k in range(dim)], axis=-1)
    prec = np.linalg.inv(cov)
    sign, logdet = np.linalg.slogdet(cov)
    ln = -0.5 * np.einsum("...i,ij,...j->...", dm, prec, dm) - 0.5 * dim * LOG_2PI - 0.5 * logdet
    lw = sum(
        np.log(np.abs(_trapz_weights(ax))).reshape([-1 if j == k else 1 for j in range(dim)])
        for k, ax in enumerate(axes)
    )
    total = lf - lq + ln + lw
    mx = float(np.max(total))
    if not np.isfinite(mx):
        return -math.inf
    return mx + math.log(float(np.sum(np.exp(total - mx))))


# ---------------------------------------------------------------------------------------------
# The evidence.


def log_evidence4(
    pb: Problem, s: Structure, kinds: np.ndarray, prior: Any, n: int | None = None
) -> dict[str, float]:
    """Version 4's log evidence of a history fitted to the posterior, by part: ``fit``
    (−cost/2), ``prior`` (the non-integrated factors at the fit), ``gauss`` (the expansion's
    integral), ``blocks`` (Σ log E[F/q])."""
    t = pb[0]
    m = s.spans.shape[0]
    t_end = float(t[-1])
    x0, idx, h, g, _r, q, range0 = _expansion(pb, s, kinds, prior)
    gauss, cov = _gauss_const(h, g)
    rd = _resid(pb, s.theta, s.spans)
    out = {
        "fit": -0.5 * float(rd @ rd),
        "prior": _nonblock_log_prior(prior, s.theta, s.spans, kinds, t_end, range0),
        "gauss": gauss,
    }
    # The expansion is centred at x0, where its value is exp(−½|r|²): the bearings' part is
    # "fit" and the kept prior rows' part is inside their densities in "prior".
    if not np.isfinite(gauss):
        out["blocks"] = -math.inf
        out["total"] = -math.inf
        return out
    mu_all = x0[idx] - cov @ g
    where = {p: k for k, p in enumerate(idx)}
    blocks = 0.0
    for kind, i, pos in _blocks(m, kinds):
        sel = [where[p] for p in pos]
        mu = mu_all[sel]
        c = cov[np.ix_(sel, sel)]
        blocks += _block_integral(prior, kind, i, pos, x0, m, kinds, mu, c, q, t_end, n)
    out["blocks"] = blocks
    out["total"] = float(out["fit"] + out["prior"] + out["gauss"] + out["blocks"])
    out["legs"] = _legs_none(prior, t_end) if m == 0 else 0.0  # for ``hedge.with_quiet``
    return out


def oracle_log_evidence(
    pb: Problem, s: Structure, kinds: np.ndarray, prior: Any, n: int = 25
) -> dict[str, float]:
    """The same expansion with every block integrated jointly on one product grid (a test
    oracle for histories of at most one manoeuvre; four dimensions at most)."""
    t = pb[0]
    m = s.spans.shape[0]
    if m > 1:
        raise ValueError("the oracle integrates histories of at most one manoeuvre")
    t_end = float(t[-1])
    x0, idx, h, g, _r, q, range0 = _expansion(pb, s, kinds, prior)
    gauss, cov = _gauss_const(h, g)
    rd = _resid(pb, s.theta, s.spans)
    out = {
        "fit": -0.5 * float(rd @ rd),
        "prior": _nonblock_log_prior(prior, s.theta, s.spans, kinds, t_end, range0),
        "gauss": gauss,
    }
    if m == 0:
        out["blocks"] = 0.0
        out["total"] = float(sum(out.values()))
        return out
    mu_all = x0[idx] - cov @ g
    where = {p: k for k, p in enumerate(idx)}
    blocks = _blocks(m, kinds)
    pos_all = [p for _k, _i, pos in blocks for p in pos]
    sel = [where[p] for p in pos_all]
    mu = mu_all[sel]
    c = cov[np.ix_(sel, sel)]
    dim = len(pos_all)
    # A grid in whitened coordinates (y = mu + L z), so the Gaussian's ridges are resolved;
    # the solver's box and the fit's sign enter as an indicator on F.
    chol = np.linalg.cholesky(c)
    z1 = np.linspace(-SPREAD, SPREAD, n)
    zs = np.meshgrid(*([z1] * dim), indexing="ij")
    zv = np.stack(zs, axis=-1)
    yv = mu + zv @ chol.T
    mesh = [yv[..., k] for k in range(dim)]
    ok = np.ones(mesh[0].shape, dtype=bool)
    for k, ps in enumerate(pos_all):
        lo, hi = _box(ps, m, t_end)
        val = mesh[k]
        if 4 <= ps < 4 + 2 * m:
            sgn = 1.0 if x0[ps] >= 0.0 else -1.0
            val = sgn * val
        ok &= (val >= lo) & (val <= hi)
    lf = np.zeros(mesh[0].shape)
    k0 = 0
    for kind, i, pos in blocks:
        lf = lf + _block_log_factor(prior, kind, i, pos, x0, m, kinds, mesh[k0 : k0 + len(pos)])
        k0 += len(pos)
    dev = np.stack([mesh[k] - x0[ps] for k, ps in enumerate(pos_all)], axis=-1)
    lq = -0.5 * sum(q[ps] * dev[..., k] ** 2 for k, ps in enumerate(pos_all))
    # N(y; mu, c) dy = N(z; 0, I) dz
    ln = -0.5 * np.sum(zv * zv, axis=-1) - 0.5 * dim * LOG_2PI
    lw = sum(
        np.log(_trapz_weights(z1)).reshape([-1 if j == k else 1 for j in range(dim)])
        for k in range(dim)
    )
    total = np.where(ok, lf - lq + ln + lw, -np.inf)
    mx = float(np.max(total))
    out["blocks"] = mx + math.log(float(np.sum(np.exp(total - mx))))
    out["total"] = float(out["fit"] + out["prior"] + out["gauss"] + out["blocks"])
    return out
