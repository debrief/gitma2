"""Spec 046's stored pieces of ``ctl`` (``timelate.unc``): ``ctl_parts`` declares what
``solve_ctl`` declares, and ``readout``'s range sd is spec 018's ``range_sd`` on a log scale."""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from tma2.timelate.adapt import range_sd
from tma2.timelate.arc import arc_states
from tma2.timelate.carry import solve_ctl
from tma2.timelate.prior import ManoeuvrePrior
from tma2.timelate.retest import Problem
from tma2.timelate.unc import ctl_parts, evidences, readout

ROOT = Path(__file__).resolve().parents[2]
RANGES = json.loads((ROOT / "configs/timelate/tl-ranges.json").read_text())
BROAD = json.loads((ROOT / "configs/timelate/tl-broad.json").read_text())
SETTINGS = {"steps": 2, "max_manoeuvres": 2, "candidates": 5}
SIGMA = math.radians(1.0)
THETA = np.array([6000.0, 9000.0, math.radians(250.0), 5.0])


def _problem(seed: int = 3) -> Problem:
    t = np.arange(0.0, 1801.0, 10.0)
    ox = np.where(t < 900.0, 0.0, 4.0 * (t - 900.0))
    oy = np.where(t < 900.0, 4.0 * t, 3600.0)
    st = arc_states(THETA, t, np.zeros((0, 2)))
    b = np.arctan2(st[:, 0] - ox, st[:, 1] - oy)
    e = np.random.default_rng(seed).normal(0, 1, t.size)
    return (t, ox, oy, b + SIGMA * e, np.ones(t.size, dtype=bool), SIGMA)


def _priors() -> dict[str, ManoeuvrePrior]:
    return {
        "v3": ManoeuvrePrior.from_ranges(RANGES, 3),
        "broad": ManoeuvrePrior.from_ranges(BROAD, 3),
    }


def test_parts_declare_what_ctl_declares() -> None:
    pb, priors = _problem(), _priors()
    nan = np.full((pb[0].size, 4), np.nan)
    ref = solve_ctl(pb, priors, nan, np.zeros((0, 2)), SETTINGS)
    parts = ctl_parts(pb, priors, nan, np.zeros((0, 2)), SETTINGS)
    assert ref is not None and parts is not None
    h = parts["path"][parts["declared"]]
    np.testing.assert_array_equal(h.fit.states, ref[0])
    np.testing.assert_array_equal(h.fit.spans, ref[1])
    ev = evidences(parts)
    assert len(ev["cands"]) == len(parts["cands"]) and len(ev["path"]) == len(parts["path"])
    assert all(np.isfinite(ev["cands"]))


def test_readout_range_is_range_sd_on_log_scale() -> None:
    pb, priors = _problem(), _priors()
    nan = np.full((pb[0].size, 4), np.nan)
    parts = ctl_parts(pb, priors, nan, np.zeros((0, 2)), SETTINGS)
    assert parts is not None
    h, prior = parts["path"][parts["declared"]], priors[parts["key"]]
    rows = np.arange(0, pb[0].size, 30)
    q, sd = readout(parts["px"], h, prior, rows)
    rsd = range_sd(parts["px"], h, prior)[rows]
    rng = np.exp(q[:, 0])
    np.testing.assert_allclose(sd[:, 0], rsd / rng, rtol=2e-3)  # forward differences of log r vs r
    st = h.fit.states[rows]
    np.testing.assert_allclose(q[:, 2], np.hypot(st[:, 2], st[:, 3]))
    assert np.isfinite(sd).all() and (sd > 0).all()
    # course sd in radians small on a determined held-course target at the end
    assert sd[-1, 1] < 0.5


def test_statement_parts_slot_zero_is_ctl() -> None:
    from tma2.timelate.run14 import CAND_MAX, statement_parts

    pb, priors = _problem(), _priors()
    nan = np.full((pb[0].size, 4), np.nan)
    ref = solve_ctl(pb, priors, nan, np.zeros((0, 2)), SETTINGS)
    rows = np.arange(0, pb[0].size, 30)
    out = statement_parts(pb, priors, nan, np.zeros((0, 2)), SETTINGS, rows)
    assert ref is not None and out is not None
    track, q, sd, rec = out
    np.testing.assert_array_equal(track, ref[0])
    assert q.shape == (rows.size, 1 + CAND_MAX, 3) == sd.shape
    n = min(len(rec["cands"]), CAND_MAX)
    assert np.isfinite(q[:, : 1 + n]).all() and np.isnan(q[:, 1 + n :]).all()
    assert len(rec["path"]) > rec["declared"] >= 0


def test_study14_reads_a_calibrated_statement_as_calibrated() -> None:
    from tma2.timelate.study14 import NAMES, rule14, study_split14

    rng = np.random.default_rng(1)
    periods, rows, k = 200, 20, 11
    sd = np.full((periods * rows, k, 3), 0.05)
    truth = np.zeros((periods * rows, 3))
    q = np.full((periods * rows, k, 3), np.nan)
    q[:, 0] = rng.normal(0, 0.05, (periods * rows, 3))
    q[:, 1] = q[:, 0]  # one candidate, the declared history itself: no spread
    arr = {
        "q_ctl": q,
        "sd_ctl": sd,
        "q_true": truth,
        "period": np.repeat(np.arange(periods), rows),
        "bound": np.tile(np.linspace(0.01, 0.1, rows), periods)[:, None].repeat(3, 1),
    }
    recs = []
    for o in range(periods):
        right = o % 2 == 0  # half the declared histories right
        spans = [[100.0, 200.0]] if right else [[900.0, 1000.0]]
        recs.append(
            {
                "ordinal": o,
                "true": [[100.0, 200.0]],
                "true_cut": [False],
                "ctl": {
                    "spans": spans,
                    "declared": 0,
                    "path": [{"spans": spans, "evidence": 0.0}],
                    "cands": [
                        {"spans": spans, "evidence": 0.0},
                        {"spans": [[1500.0, 1600.0]], "evidence": 0.0},
                    ],
                },
            }
        )
    frozen = {
        "temperature": 1.0,
        "recalibration": {"c0": 0.0, "c1": 1.0},
        "bound_cuts": [0.04, 0.07],
        "scales": {n: {"a": 1.0, "b": 0.0, "constant": 0.2} for n in NAMES},
    }
    r = study_split14(arr, recs, frozen)
    for n in NAMES:
        assert abs(r["intervals"][n]["coverage"] - 0.9) < 0.02
        assert r["intervals"][n]["constant_over_statement"]["lo"] > 1.0
    assert abs(r["history"]["stated_mean"] - 0.5) < 1e-9  # two equal evidences
    assert abs(r["history"]["right_mean"] - 0.5) < 1e-9
    rule = {"split": "man2", "coverage_band": [0.85, 0.95], "history_band": [0.8, 1.25]}
    out = rule14({"man2": r}, rule)
    assert all(out["shown"].values()), out
