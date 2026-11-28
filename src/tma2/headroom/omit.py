"""Spec 040 E1: what it costs the solve to leave one true target change out.

For a scenario and a data cut-off row k, the told-truth solve is run on the bearings up to k
with every true change begun by k, and again with each of those changes removed in turn (the
others held). The rise in cost is the change's omission cost at k: how strongly the bearings up
to k say that the change happened. Two costs are kept:

* ``plain``: the plain solve's sum of squared bearing residuals over σ² (so 25 means 25 σ²);
* ``white``: the robust solve's whitened χ², with the error model and Huber weights fitted on
  the full structure and held for the omissions (so that reweighting cannot absorb one).

Everything here is an oracle: it reads the true manoeuvre table. A refit that lands in a lower
minimum with the change removed gives a negative rise; it is floored at zero and counted.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any

import numpy as np

from tma2.headroom.cov import ErrorModel
from tma2.headroom.estimators import (
    Item,
    RobustSettings,
    _unweight,
    _whiteners,
    robust_model,
    used,
)
from tma2.headroom.gls import WhitenedLayer, solve
from tma2.physics.segmentation import oracle_inputs
from tma2.references.classical import BearingData
from tma2.segment.score import g5_rows

BATCH = 32


def cutoffs(meta: dict[str, Any], n: int) -> dict[str, list[int]]:
    """The data cut-offs of one scenario: the scored rows, the last row, and for each change the
    row before the next change begins (the last row for the final change)."""
    ms = meta.get("manoeuvres") or []
    nxt = [int(ms[j + 1]["start_index"]) - 1 if j + 1 < len(ms) else n - 1 for j in range(len(ms))]
    return {"scored": g5_rows(meta, n), "all": [n - 1], "next": nxt}


def _chi2(w: np.ndarray, raw_b: np.ndarray) -> float:
    v = w @ raw_b[: w.shape[0]]
    return float(v @ v)


def _solve_chi2(
    layer: WhitenedLayer, items: list[Item], ws: list[np.ndarray], r_max: int
) -> list[float]:
    out: list[float] = []
    for s in range(0, len(items), BATCH):
        part, wp = items[s : s + BATCH], ws[s : s + BATCH]
        o, raw = solve(layer, part, wp, r_max)
        st = o.state.numpy()
        out += [
            _chi2(wp[b], raw[b]) if np.isfinite(st[b]).all() else float("nan")
            for b in range(len(part))
        ]
    return out


def _robust_whitener(
    layer: WhitenedLayer, item: Item, r_max: int, settings: RobustSettings
) -> np.ndarray:
    d, k, inp = item
    models = [ErrorModel(d.sigma)]
    extras: list[np.ndarray | None] = [None]
    _, raw = solve(layer, [item], _whiteners([item], models, extras), r_max)
    for _ in range(settings.outer):
        m, e = robust_model(
            _unweight([item], raw)[0], used(d, k, inp), float(d.t[1] - d.t[0]), d.sigma, settings
        )
        models, extras = [m], [e]
        _, raw = solve(layer, [item], _whiteners([item], models, extras), r_max)
    return _whiteners([item], models, extras)[0]


def omission_costs(
    layer: WhitenedLayer,
    d: BearingData,
    meta: dict[str, Any],
    rows: list[int],
    settings: RobustSettings | None,
    z_noise_free: np.ndarray | None = None,
) -> dict[int, dict[str, list[float | None]]]:
    """{cut-off row: {"plain": [...], "white": [...], "plain_nf": [...]}}: one entry per change
    of the scenario's table, None where the change has not begun by the row. ``white`` needs
    ``settings``; ``plain_nf`` needs the scenario's noise-free bearings."""
    ms = meta.get("manoeuvres") or []
    out: dict[int, dict[str, list[float | None]]] = {}
    for k in sorted(set(rows)):
        begun = [j for j, m in enumerate(ms) if int(m["start_index"]) <= k]
        res: dict[str, list[float | None]] = {}

        def run(dd: BearingData, key: str, robust: bool, k: int = k, begun: list[int] = begun,
                res: dict[str, list[float | None]] = res) -> None:  # fmt: skip
            def inputs(spans: list[dict[str, Any]]) -> Item | None:
                inp = oracle_inputs(dd.t, dd.ox, dd.oy, dd.z, dd.valid, k, spans, True)
                return None if inp is None else (dd, k, inp)

            full = inputs([ms[j] for j in begun])
            vals: list[float | None] = [None] * len(ms)
            if full is None or not begun:
                res[key] = vals
                return
            items = [full]
            for j in begun:
                it = inputs([ms[i] for i in begun if i != j])
                assert it is not None
                items.append(it)
            if robust:
                assert settings is not None
                w = _robust_whitener(layer, full, dd.n, settings)
                ws = [w] * len(items)
            else:
                ws = _whiteners(items, [ErrorModel(dd.sigma)] * len(items), [None] * len(items))
            chi = _solve_chi2(layer, items, ws, dd.n)
            for pos, j in enumerate(begun):
                dv = chi[pos + 1] - chi[0]
                vals[j] = float(dv) if np.isfinite(dv) else None
            res[key] = vals

        run(d, "plain", False)
        if settings is not None:
            run(d, "white", True)
        if z_noise_free is not None:
            run(replace(d, z=np.asarray(z_noise_free, dtype=np.float64)), "plain_nf", False)
        out[k] = res
    return out
