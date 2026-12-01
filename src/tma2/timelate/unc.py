"""Spec 046: what ``ctl`` knows about its own uncertainty, stored so that a statement can be
fitted and read offline.

``ctl_parts`` is ``carry.solve_ctl`` with its pieces kept: the problem it solved (edited,
correlation-widened bearings), the pooled candidates, the elimination path and the declared
member. ``readout`` gives, for one history, its log range, course and speed at chosen rows
and their Laplace sds: the curvature of the history's posterior (bearings and prior, as the
evidence uses; spec 018's ``range_sd`` extended to course and speed) carried to each quantity by
the arc model. NaN where the curvature is singular.
"""

from __future__ import annotations

from typing import Any

import numpy as np

from .arc import arc_states
from .carry import _search
from .corr import MIN_SHARE, edited, effective, estimate
from .hedge import declared, elimination_path, pool, with_quiet
from .prior import open_precision, prior_residuals
from .retest import Problem, _jacobian, _pack, _resid, _steps, _unpack
from .search import History

MARGIN, QUIET = 1.0, 0.01


def ctl_parts(
    pb: Problem,
    priors: dict[str, Any],
    c_states: np.ndarray,
    spc: np.ndarray,
    settings: dict[str, Any],
) -> dict[str, Any] | None:
    """``ctl``'s solve with its pieces: ``px`` (the problem solved), ``cands`` [(History, tag)],
    ``path`` [History], ``declared`` (index into ``path``), ``key`` (the prior of the path).
    None when the searches give no candidate (as ``solve_ctl``)."""
    pe, _n = edited(pb)
    share_e, tau_e = estimate(pe)
    px = effective(pe, share_e, tau_e) if share_e >= MIN_SHARE else pe
    which = "ctl" if share_e >= MIN_SHARE else "edit"
    top = int(settings["candidates"])
    s = {**settings, "candidates": top}
    sets = [
        [(h, f"{which}/{key}") for h, _p in _search(px, priors[key], c_states, spc, s, None)]
        for key in ("v3", "broad")
    ]
    cands = pool(sets, top)
    if not cands:
        return None
    h0, tag0 = cands[0]
    key = tag0.split("/")[1]
    path = elimination_path(px, h0, priors[key])
    return {
        "px": px,
        "cands": cands,
        "path": path,
        "declared": declared(path, MARGIN, QUIET),
        "key": key,
        "share": [share_e, tau_e, bool(share_e >= MIN_SHARE)],
    }


def _quantities(pb: Problem, states: np.ndarray, rows: np.ndarray) -> np.ndarray:
    """[n, 3] log range, course (rad, atan2(vx, vy)) and speed at ``rows``."""
    _t, ox, oy, *_ = pb
    st = states[rows]
    rng = np.hypot(st[:, 0] - ox[rows], st[:, 1] - oy[rows])
    out: np.ndarray = np.stack(
        [np.log(rng), np.arctan2(st[:, 2], st[:, 3]), np.hypot(st[:, 2], st[:, 3])], axis=1
    )
    return out


def readout(pb: Problem, h: History, prior: Any, rows: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """([n, 3] the history's log range, course, speed at ``rows``; [n, 3] their Laplace sds)."""
    t, ox, oy, *_ = pb
    s, kinds = h.fit, h.kinds
    m = s.spans.shape[0]
    x = _pack(s.theta, s.spans)
    mask = np.ones(x.size, dtype=bool)
    mask[4 : 4 + 2 * m] = kinds.reshape(-1)
    idx = np.flatnonzero(mask)

    def f(y: np.ndarray) -> np.ndarray:
        th, sp = _unpack(y, m)
        return np.concatenate([_resid(pb, th, sp), prior_residuals(prior, th, sp, kinds)])

    def q(y: np.ndarray) -> np.ndarray:
        th, sp = _unpack(y, m)
        return _quantities(pb, arc_states(th, t, sp), rows)

    q0 = q(x)
    jac = _jacobian(f, x, f(x), idx, m)
    range0 = float(np.hypot(s.theta[0] - ox[0], s.theta[1] - oy[0]))
    stand_in = open_precision(prior, s.theta, s.spans, kinds, range0, float(t[-1]))
    hess = jac.T @ jac + np.diag(stand_in[idx])
    steps = _steps(m)
    g = np.empty((rows.size, 3, idx.size))
    for k, p in enumerate(idx):
        up = x.copy()
        up[p] += steps[p]
        d = q(up) - q0
        d[:, 1] = (d[:, 1] + np.pi) % (2 * np.pi) - np.pi
        g[:, :, k] = d / steps[p]
    try:
        cov = np.linalg.inv(hess)
    except np.linalg.LinAlgError:
        return q0, np.full(q0.shape, np.nan)
    var = np.einsum("rcp,pq,rcq->rc", g, cov, g)
    sd: np.ndarray = np.sqrt(np.where(var >= 0.0, var, np.nan))
    return q0, sd


def evidences(parts: dict[str, Any], quiet: float = QUIET) -> dict[str, list[float]]:
    """The evidences a statement reads: the candidates' (with the declaration's quiet
    probability) and the path's members'."""
    return {
        "cands": [float(with_quiet(h, quiet)) for h, _t in parts["cands"]],
        "path": [float(with_quiet(h, quiet)) for h in parts["path"]],
    }
