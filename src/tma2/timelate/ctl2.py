"""``ctl v2`` (spec 042): ``ctl`` with prior version 4, nothing else changed.

``ctl`` (``carry.solve_ctl``) searches under Annex B's prior and the broadened one, pools the
candidates and declares a history on the first candidate's elimination path at margin 1 with
quiet probability 0.01. ``solve_ctl2`` is that, line for line, with the priors it is given
(version 4 for ``ctl v2``; any subset of version 4's repairs for the development record) and one
change under the "start" repair: the path's last step, the history with no manoeuvre, is fitted
from the best of the search's nominal starts as well as from the history before it, and the
better evidence is kept (``ctl`` refits it from the one history before it only; spec 015's panel
found that flipped 2 of 212 declarations).

With priors without the "start" repair, ``solve_ctl2`` is ``solve_ctl`` (tested).
"""

from __future__ import annotations

from typing import Any

import numpy as np

from .arc import fit_arc
from .carry import MARGIN, QUIET, _search
from .corr import MIN_SHARE, edited, effective, estimate
from .hedge import declared, elimination_path, pool
from .retest import Problem
from .run import nominal_starts
from .search import History, _score


def best_quiet(pb: Problem, prior: Any, given: History | None = None) -> History:
    """The no-manoeuvre history with the highest evidence among fits from each nominal start
    (and from ``given``'s state, when given)."""
    t, ox, oy, z, v, sigma = pb
    none, k0 = np.zeros((0, 2)), np.zeros((0, 2), dtype=bool)
    best = given
    for q0 in nominal_starts(pb):
        f = fit_arc(t, ox, oy, z, v, sigma, none, q0)
        h = _score(pb, f.theta, none, k0, prior)
        if best is None or h.evidence > best.evidence:
            best = h
    assert best is not None
    return best


def elimination_path2(pb: Problem, top: History, prior: Any) -> list[History]:
    """``hedge.elimination_path``; under the "start" repair its last history (no manoeuvre)
    is the best of that refit and the fits from the nominal starts."""
    path = elimination_path(pb, top, prior)
    if "start" in getattr(prior, "repairs", ()) and path[-1].fit.spans.shape[0] == 0:
        path[-1] = best_quiet(pb, prior, path[-1])
    return path


def solve_ctl2(
    pb: Problem,
    priors: dict[str, Any],
    c_states: np.ndarray,
    spc: np.ndarray,
    settings: dict[str, Any],
) -> tuple[np.ndarray, np.ndarray, dict[str, Any]] | None:
    """``ctl`` on ``pb`` under ``priors`` (keys "v3" and "broad", as ``ctl``'s). Returns the
    declared track [rows, 4], its spans and a record (kinds, the first candidate, the path),
    or None when the searches give no candidate."""
    pe, n_edit = edited(pb)
    share_e, tau_e = estimate(pe)
    px = effective(pe, share_e, tau_e) if share_e >= MIN_SHARE else pe
    which = "ctl" if share_e >= MIN_SHARE else ("edit" if n_edit else "plain")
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
    path = elimination_path2(px, h0, priors[tag0.split("/")[1]])
    i = declared(path, MARGIN, QUIET)
    h = path[i]
    info = {
        "tag": tag0,
        "kinds": h.kinds.copy(),
        "path_counts": [int(p.fit.spans.shape[0]) for p in path],
        "path_evidence": [float(p.evidence) for p in path],
        "path_legs": [float(p.parts.get("legs", 0.0)) for p in path],  # re-declaration offline
        "declared": i,
        "first_spans": h0.fit.spans.copy(),
        "first_kinds": h0.kinds.copy(),
    }
    return h.fit.states, h.fit.spans, info
