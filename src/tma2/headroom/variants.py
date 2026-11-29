"""Spec 040 E3: the true structure, altered (oracles), and hard limits inside the solve.

``alter`` turns a scenario's true manoeuvre table into the table an oracle variant is told:
every transition shifted, its length fixed about the true midpoint, its midpoint jittered, or
only the changes whose omission cost passes a threshold. Rules for the edges are fixed here:

* a transition keeps at least one row and stays inside the window;
* after any alteration, neighbouring transitions keep a steady leg of at least ``L_MIN`` rows
  between them: a later transition is pushed later (and then clipped at the window's end);
* the number of transitions moved by a clip is returned, so that it can be reported.

``BoundedLayer`` is ``headroom.gls.WhitenedLayer`` with one-sided penalty rows that hold the
target's speed on each steady leg and its range at the first row inside given limits
(``physics/layer.py`` is not edited).
"""

from __future__ import annotations

from typing import Any

import numpy as np
import torch
from torch import Tensor

from tma2.headroom.gls import WhitenedLayer
from tma2.physics.layer import safe_sqrt
from tma2.physics.segmentation import LayerInputs
from tma2.references.classical import BearingData

L_MIN = 30  # rows of steady leg kept between transitions (5 min at 10 s)
BOUND_ROWS = 8  # speed checks per item (legs, most recent first)


def alter(
    manoeuvres: list[dict[str, Any]],
    n: int,
    dt: float,
    variant: dict[str, Any],
    index: int,
    costs: list[float] | None = None,
) -> tuple[list[dict[str, Any]], int]:
    """(the altered table, transitions moved by a clip). ``variant``: one of ``shift_s``,
    ``len_s``, ``jitter_s`` (with ``seed``), ``min_cost`` (needs ``costs``: one omission cost per
    change, in the table's order); an empty variant returns the table unchanged."""
    out = [dict(m) for m in manoeuvres]
    if not variant or not out:
        return out, 0
    if "min_cost" in variant:
        if costs is None or len(costs) != len(out):
            raise ValueError(f"scenario {index}: omission costs do not match the changes")
        return [m for m, c in zip(out, costs, strict=True) if c >= float(variant["min_cost"])], 0
    rng = np.random.default_rng([int(variant.get("seed", 0)), int(index)])
    want: list[tuple[int, int]] = []
    for m in out:
        a, b = int(m["start_index"]), int(m["end_index"])
        if "shift_s" in variant:
            s = int(round(float(variant["shift_s"]) / dt))
            a, b = a + s, b + s
        elif "jitter_s" in variant:
            s = int(round(float(rng.normal(0.0, float(variant["jitter_s"]))) / dt))
            a, b = a + s, b + s
        elif "len_s" in variant:
            ln = max(1, int(round(float(variant["len_s"]) / dt)))
            a = int(round(0.5 * (a + b) - 0.5 * ln))
            b = a + ln
        else:
            raise ValueError(f"unknown variant {variant}")
        want.append((a, b))
    clipped = 0
    prev_end = -L_MIN
    for m, (a, b) in zip(out, want, strict=True):
        ln = max(1, b - a)
        a2 = max(a, 1, prev_end + L_MIN)
        b2 = a2 + ln
        if b2 > n - 1:
            b2 = n - 1
            a2 = max(1, min(a2, b2 - 1))
        clipped += int((a2, b2) != (a, b))
        m["start_index"], m["end_index"] = a2, b2
        prev_end = b2
    return out, clipped


class BoundedLayer(WhitenedLayer):
    """One-sided penalties: speed at up to ``BOUND_ROWS`` times and range at the first row."""

    def __init__(self, **kw: Any) -> None:
        super().__init__(**kw)
        if self.knots == 0:
            raise ValueError("the bounded layer is built for the layer with knots")
        # tk [B, Q] times of the speed checks, on [B, Q] 0/1; limits (lo, hi) for speed and range
        self.checks: tuple[Tensor, Tensor] | None = None
        self.speed: tuple[float, float] = (0.0, 1e9)
        self.range0: tuple[float, float] = (0.0, 1e12)
        self.tol = 0.02

    def _raw(self, theta: Tensor, *args: Tensor) -> tuple[Tensor, Tensor]:
        r, jac = super()._raw(theta, *args)
        if self.checks is None:
            return r, jac
        t, ox, oy, _z, _sw, t_knots, c, _s, _order, _ref = args
        tk, on = self.checks
        n = theta.shape[0] // tk.shape[0]
        zero = torch.zeros(theta.shape[0], dtype=theta.dtype)
        one = torch.ones(theta.shape[0], dtype=theta.dtype)
        rows, jrows = [], []

        def penalty(val: Tensor, grad: Tensor, lo: float, hi: float, w: Tensor) -> None:
            over = torch.relu(val - hi) / (self.tol * hi)
            under = torch.relu(lo - val) / (self.tol * max(lo, 1e-9))
            # d(over − under)/d val is positive on both sides. Until 2026-11-29 the lower side
            # carried a minus sign, so an iterate under a floor was pushed further under: every
            # T-bounds figure of spec 040's quoted run is that fault (panel, review 2).
            sign = (val > hi).to(theta.dtype) / (self.tol * hi) + (val < lo).to(theta.dtype) / (
                self.tol * max(lo, 1e-9)
            )
            rows.append(((over - under) * w).unsqueeze(1))
            jrows.append((grad * (sign * w).unsqueeze(1)).unsqueeze(1))

        for q in range(tk.shape[1]):
            tq = tk[:, q].repeat_interleave(n, dim=0).unsqueeze(1)
            wq = on[:, q].repeat_interleave(n, dim=0)
            state, g, _ = self._knot_state(
                theta, t, tq, c, t_knots, theta[:, 0:2], theta[:, 2:4], zero, one
            )
            u = state[:, 2:4]
            sp = safe_sqrt((u * u).sum(dim=1))
            dirn = u / sp.clamp_min(1e-9).unsqueeze(1)
            grad = (dirn.unsqueeze(1) @ g[:, 2:4, :])[:, 0, :]
            penalty(sp, grad, self.speed[0], self.speed[1], wq)
        t0 = t[:, 0:1]
        state, g, _ = self._knot_state(
            theta, t, t0, c, t_knots, theta[:, 0:2], theta[:, 2:4], zero, one
        )
        rel = state[:, 0:2] - torch.stack([ox[:, 0], oy[:, 0]], dim=1)
        rng = safe_sqrt((rel * rel).sum(dim=1))
        dirn = rel / rng.clamp_min(1e-9).unsqueeze(1)
        grad = (dirn.unsqueeze(1) @ g[:, 0:2, :])[:, 0, :]
        penalty(rng, grad, self.range0[0], self.range0[1], one)
        return torch.cat([r, *rows], dim=1), torch.cat([jac, *jrows], dim=1)


def check_times(d: BearingData, k: int, inp: LayerInputs) -> list[float]:
    """Times of the speed checks for one item: the scored row, and the midpoint of each earlier
    stretch of at least ``L_MIN`` rows between the segmentation's knots (most recent first)."""
    knots = [int(i) for i in np.flatnonzero(inp.changepoint[: k + 1] > 0)]
    edges = [0, *knots, k]
    mids = [
        0.5 * (float(d.t[a]) + float(d.t[b]))
        for a, b in zip(edges[:-1], edges[1:], strict=True)
        if b - a >= L_MIN
    ]
    return [float(d.t[k]), *reversed(mids)][:BOUND_ROWS]


def set_checks(layer: BoundedLayer, items: list[tuple[BearingData, int, LayerInputs]]) -> None:
    tk = np.zeros((len(items), BOUND_ROWS))
    on = np.zeros((len(items), BOUND_ROWS))
    for b, (d, k, inp) in enumerate(items):
        ts = check_times(d, k, inp)
        tk[b, : len(ts)] = ts
        on[b, : len(ts)] = 1.0
    layer.checks = (torch.tensor(tk, dtype=torch.float64), torch.tensor(on, dtype=torch.float64))
