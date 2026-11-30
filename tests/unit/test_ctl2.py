"""``ctl v2`` (spec 042): ``solve_ctl2`` is ``ctl`` without the "start" repair, and under it
the no-manoeuvre history is fitted from the best start."""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from tma2.timelate.arc import arc_states
from tma2.timelate.carry import solve_ctl
from tma2.timelate.ctl2 import best_quiet, elimination_path2, solve_ctl2
from tma2.timelate.prior import ManoeuvrePrior
from tma2.timelate.retest import Problem
from tma2.timelate.search import History, _score

ROOT = Path(__file__).resolve().parents[2]
RANGES = json.loads((ROOT / "configs/timelate/tl-ranges.json").read_text())
BROAD = json.loads((ROOT / "configs/timelate/tl-broad.json").read_text())
SETTINGS = {"steps": 2, "max_manoeuvres": 2, "candidates": 5}


def _priors(version: int, repairs: set[str] | None = None) -> dict[str, ManoeuvrePrior]:
    return {
        "v3": ManoeuvrePrior.from_ranges(RANGES, version, repairs=repairs),
        "broad": ManoeuvrePrior.from_ranges(BROAD, version, repairs=repairs),
    }


def _problem() -> Problem:
    t = np.arange(0.0, 1801.0, 10.0)
    ox = np.where(t < 900.0, 0.0, 4.0 * (t - 900.0))
    oy = np.where(t < 900.0, 4.0 * t, 3600.0)
    theta = np.array([6000.0, 9000.0, math.radians(250.0), 5.0, math.radians(60.0), 0.0])
    st = arc_states(theta, t, np.array([[1200.0, 1320.0]]))
    sigma = math.radians(1.0)
    z = np.arctan2(st[:, 0] - ox, st[:, 1] - oy) + np.random.default_rng(3).normal(0, sigma, t.size)
    return (t, ox, oy, z, np.ones(t.size, dtype=bool), sigma)


def test_without_start_repair_is_ctl() -> None:
    pb = _problem()
    priors = _priors(3)
    nan = np.full((pb[0].size, 4), np.nan)
    a = solve_ctl(pb, priors, nan, np.zeros((0, 2)), SETTINGS)
    b = solve_ctl2(pb, priors, nan, np.zeros((0, 2)), SETTINGS)
    assert a is not None and b is not None
    assert np.array_equal(a[0], b[0]) and np.array_equal(a[1], b[1])


def test_best_quiet_beats_a_bad_start() -> None:
    pb = _problem()
    p4 = _priors(4)["v3"]
    none, k0 = np.zeros((0, 2)), np.zeros((0, 2), dtype=bool)
    fit = _score(pb, np.array([60000.0, -40000.0, 0.3, 9.0]), none, k0, p4)
    bad = History(fit.fit, fit.kinds, -1e6, fit.parts)  # a refit stuck far from the minimum
    best = best_quiet(pb, p4, bad)
    assert best is not bad and best.evidence > -1e5
    assert best_quiet(pb, p4).evidence == best.evidence
    good = History(fit.fit, fit.kinds, best.evidence + 1.0, fit.parts)
    assert best_quiet(pb, p4, good) is good


def test_path_ends_at_best_quiet_under_start_repair() -> None:
    pb = _problem()
    p4 = _priors(4)["v3"]
    p_no = _priors(4, {"quad", "both", "speed", "tail", "short"})["v3"]
    theta = np.array([6000.0, 9000.0, math.radians(250.0), 5.0, math.radians(60.0), 0.0])
    top = _score(pb, theta, np.array([[1200.0, 1320.0]]), np.array([[True, False]]), p4)
    path = elimination_path2(pb, top, p4)
    plain = elimination_path2(pb, top, p_no)
    assert path[-1].fit.spans.shape[0] == 0
    assert path[-1].evidence >= plain[-1].evidence - 1e-9
    nan = np.full((pb[0].size, 4), np.nan)
    out = solve_ctl2(pb, _priors(4), nan, np.zeros((0, 2)), SETTINGS)
    assert out is not None and np.isfinite(out[0]).all()
