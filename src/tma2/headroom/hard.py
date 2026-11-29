"""Spec 041: the cut control with its declaration left open, and cheaper searches.

``cut_path`` runs what ``headroom.cut.cut_state`` runs (spec 039: ``timelate.carry.solve_ctl``
on the bearings up to row k) but stops before the declaration and keeps the whole elimination
path: the best history found and then the best with one manoeuvre fewer, down to none, each with
its evidence and its state at the row. ``declare`` then chooses one history from the path by a
margin, a quiet probability and, optionally, a gate on a split scan's statistic. So one search
serves every declaration setting; with margin 1, quiet 0.01 and no gate it is the cut control
itself (tested). Nothing here reads the truth; the time-late code is used unchanged.

Cheaper searches (``Search``): fewer steps or candidates, one prior only, and a warm start from
the history declared at the previous scored row in place of the start from nothing.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import numpy as np

from tma2.references.classical import BearingData

WINDOWS_MIN: tuple[int | None, ...] = (None, 40, 20, 12)


@dataclass(frozen=True)
class Search:
    """How the histories are searched. The defaults are the cut control's."""

    steps: int | None = None  # None: the registered settings'
    candidates: int | None = None
    priors: tuple[str, ...] = ("v3", "broad")
    warm: bool = False  # start from the previous row's declared history, not from nothing


@dataclass
class Warm:
    """A declared history handed to the next scored row: the arc model's θ and its spans (s)."""

    theta: np.ndarray
    spans: np.ndarray


def _problem(d: BearingData, k: int) -> tuple[Any, float, float]:
    n = k + 1
    x0, y0 = float(d.ox[0]), float(d.oy[0])
    pb = (d.t[:n] - d.t[0], d.ox[:n] - x0, d.oy[:n] - y0, d.z[:n],
          np.asarray(d.valid[:n]) > 0, float(d.sigma))  # fmt: skip
    return pb, x0, y0


def cut_path(
    d: BearingData, k: int, search: Search | None = None, warm: Warm | None = None
) -> dict[str, Any] | None:
    """The elimination path at row k, or None when the searches give no candidate. Keys: ``path``
    (per history: ``spans`` as row pairs, ``evidence``, ``legs`` (the prior's leg term, used by
    the quiet probability), ``state`` x, y, vx, vy at row k), ``scan`` (the split scan's maximum
    on edited bearings per window), ``which``, ``edited``, ``share``, and ``warm`` for the next
    row (each history's θ and spans in seconds)."""
    from tma2.detect.scan import scan, window
    from tma2.headroom.cut import _settings
    from tma2.timelate.arc import fit_arc
    from tma2.timelate.corr import MIN_SHARE, edited, effective, estimate
    from tma2.timelate.hedge import elimination_path, pool
    from tma2.timelate.run import nominal_starts
    from tma2.timelate.search import candidate_set, evidence_search

    s = search or Search()
    settings, priors = _settings()
    steps = int(settings["steps"]) if s.steps is None else s.steps
    top = int(settings["candidates"]) if s.candidates is None else s.candidates
    most = int(settings["max_manoeuvres"])
    pb, x0, y0 = _problem(d, k)
    pe, n_edit = edited(pb)
    share, tau = estimate(pe)
    px = effective(pe, share, tau) if share >= MIN_SHARE else pe
    which = "ctl" if share >= MIN_SHARE else ("edit" if n_edit else "plain")
    t, ox, oy, z, v, sigma = px
    none = np.zeros((0, 2))
    sets = []
    for key in s.priors:
        if s.warm and warm is not None:
            seen = evidence_search(px, warm.theta, warm.spans, priors[key], most, steps)[1]
        else:
            b0 = None
            for q0 in nominal_starts(px):
                f = fit_arc(t, ox, oy, z, v, sigma, none, q0)
                if b0 is None or f.cost < b0.cost:
                    b0 = f
            assert b0 is not None
            seen = evidence_search(px, b0.theta, none, priors[key], most, steps)[1]
        sets.append([(h, f"{which}/{key}") for h, _p in candidate_set(seen, top=top)])
    cands = pool(sets, top)
    if not cands:
        return None
    h0, tag0 = cands[0]
    path = elimination_path(px, h0, priors[tag0.split("/")[1]])
    dt = float(d.t[1] - d.t[0])
    out = []
    for h in path:
        x, y, vx, vy = (float(u) for u in h.fit.states[-1])
        out.append(
            {
                "spans": [[int(round(float(a) / dt)), int(round(float(b) / dt))]
                          for a, b in np.asarray(h.fit.spans)],
                "evidence": float(h.evidence),
                "legs": float(h.parts["legs"]),
                "state": [x + x0, y + y0, vx, vy],
            }
        )  # fmt: skip
    scans: dict[str, float | None] = {}
    for w in WINDOWS_MIN:
        rows = None if w is None else int(round(w * 60 / dt))
        sc = scan(window(d, k, rows), edit=True)
        ok = sc is not None and math.isfinite(sc.maximum)
        scans["whole" if w is None else str(w)] = float(sc.maximum) if ok and sc else None
    return {
        "path": out, "scan": scans, "which": which, "edited": int(n_edit), "share": float(share),
        "prior": tag0.split("/")[1],
        "warm": [Warm(h.fit.theta.copy(), np.asarray(h.fit.spans).copy()) for h in path],
    }  # fmt: skip


def _with_quiet(h: dict[str, Any], q: float) -> float:
    """``timelate.hedge.with_quiet`` on a stored history."""
    if q <= 0.0:
        return float(h["evidence"])
    if h["spans"]:
        return float(h["evidence"]) + math.log(1.0 - q)
    legs = float(h["legs"])
    return float(h["evidence"]) - legs + math.log(q + (1.0 - q) * math.exp(legs))


def declare(
    rec: dict[str, Any],
    margin: float = 1.0,
    quiet: float = 0.01,
    gate: tuple[str, float] | None = None,
) -> int:
    """The index on the path of the declared history: ``timelate.hedge.declared`` at this margin
    and quiet probability. With ``gate`` (window, threshold) no manoeuvre is declared unless the
    split scan on that window reaches the threshold (a window too short to scan does not gate)."""
    path = rec["path"]
    if gate is not None:
        stat = rec["scan"].get(gate[0])
        if stat is not None and stat < gate[1]:
            return len(path) - 1 if not path[-1]["spans"] else _declared(path, margin, quiet)
    return _declared(path, margin, quiet)


def _declared(path: list[dict[str, Any]], margin: float, quiet: float) -> int:
    i = 0
    while (
        i + 1 < len(path) and _with_quiet(path[i], quiet) - _with_quiet(path[i + 1], quiet) < margin
    ):
        i += 1
    return i


def read_out(h: dict[str, Any], d: BearingData, k: int) -> tuple[float, float, float]:
    """(range, course, speed) of a stored history at row k."""
    x, y, vx, vy = h["state"]
    return (math.hypot(x - float(d.ox[k]), y - float(d.oy[k])),
            math.atan2(vx, vy) % (2.0 * math.pi), math.hypot(vx, vy))  # fmt: skip
