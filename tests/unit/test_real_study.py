"""Spec 049 T013: the registered readings' pieces."""

from __future__ import annotations

from typing import Any

import numpy as np

from tma2.real import study


def test_ratio_shares_and_day_bootstrap() -> None:
    a = np.array([2.0, 2.0, 4.0, 0.5, 1.0, 1.0])
    b = np.ones(6)
    days = np.array(["d1", "d1", "d2", "d2", "d3", "d3"])
    r = study.ratio(a, b, days)
    assert r["n"] == 6 and r["days"] == 3
    assert abs(r["median_ratio"] - np.sqrt(2.0)) < 1e-12
    assert r["share_2x_better"] == 1 / 6 and r["share_2x_worse"] == 0.0
    assert r["interval"][0] <= r["geometric_mean"] <= r["interval"][1]


def test_manoeuvre_counts_one_to_one_within_120_s() -> None:
    recs: list[dict[str, Any]] = [
        {
            "true": [[1000.0, 1100.0]],
            "histories": {"s": {"spans": [[950.0, 1000.0], [990.0, 1050.0]]}},
        },
        {"true": [], "histories": {"s": {"spans": [[10.0, 20.0]]}}},
        {"true": [[500.0, 600.0]], "histories": {"s": {"spans": []}}},
    ]
    c = study.manoeuvre_counts(recs, "s")
    assert (c["found"], c["missed"], c["false"]) == (1, 1, 2)
    assert c["quiet_periods"] == 1 and c["quiet_declares_any"] == 1.0


def test_recommendation_follows_the_registered_lines() -> None:
    hi = {"interval": [1.6, 3.0]}
    lo = {"interval": [0.9, 1.2]}
    rec = study.recommend(hi, lo, hi)
    assert rec["R1"].startswith("simulation does not stand in")
    assert rec["R2"].startswith("ctl's lead") and rec["R3"].startswith("adopt")
    assert study.recommend(lo, hi, lo)["R1"].startswith("simulation stands in")
