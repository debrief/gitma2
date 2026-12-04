"""``ctl`` with an error model inside its search (spec 045): ``solve_robust``.

``carry.solve_ctl`` line for line, with the problem built by ``robust.problem(pb, parts)``
and the declaration (margin, quiet probability) as arguments. With no parts and ``ctl``'s
declaration it is ``ctl`` (tested). The record keeps the whole elimination path, so that any
declaration can be read offline (FR-006, FR-010).
"""

from __future__ import annotations

from typing import Any

import numpy as np

from .carry import MARGIN, QUIET, _search
from .hedge import declared, elimination_path, pool
from .retest import Problem, _resid
from .robust import problem


def _lag_one(r: np.ndarray) -> float:
    if r.size < 3:
        return float("nan")
    d = r - r.mean()
    den = float(d @ d)
    return float(d[1:] @ d[:-1]) / den if den > 0 else float("nan")


def solve_robust(
    pb: Problem,
    priors: dict[str, Any],
    c_states: np.ndarray,
    spc: np.ndarray,
    settings: dict[str, Any],
    parts: frozenset[str] | set[str] = frozenset(),
    margin: float = MARGIN,
    quiet: float = QUIET,
) -> tuple[np.ndarray, np.ndarray, dict[str, Any]] | None:
    """The declared track [rows, 4], its spans and a record, or None when the searches give
    no candidate. The record's ``path_states`` (every path member's track) is for scoring and
    is not serialised."""
    px, model = problem(pb, parts)
    which = "robust" if model["model"] is not None else "ctl"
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
    path = elimination_path(px, h0, priors[tag0.split("/")[1]])
    i = declared(path, margin, quiet)
    h = path[i]
    t, ox, oy, z, v, sigma = px
    ok = v.astype(bool)
    raw_fn = getattr(sigma, "bias_estimate", None)
    from .arc import arc_states

    st = arc_states(h.fit.theta, t, h.fit.spans)
    raw = ((z - np.arctan2(st[:, 0] - ox, st[:, 1] - oy) + np.pi) % (2 * np.pi) - np.pi)[ok]
    resid = _resid(px, h.fit.theta, h.fit.spans)[: int(ok.sum())]
    info: dict[str, Any] = {
        "tag": tag0,
        "kinds": h.kinds.copy(),
        "declared": i,
        "first_spans": h0.fit.spans.copy(),
        "first_kinds": h0.kinds.copy(),
        "model": model,
        "bias": [] if raw_fn is None else [float(b) for b in raw_fn(raw)],
        "lag_one": _lag_one(resid),
        "path": [
            {
                "spans": p.fit.spans.tolist(),
                "kinds": p.kinds.tolist(),
                "theta": p.fit.theta.tolist(),
                "evidence": float(p.evidence),
                "parts": {k: float(x) for k, x in p.parts.items()},
            }
            for p in path
        ],
        "path_states": [p.fit.states for p in path],
    }
    return h.fit.states, h.fit.spans, info
