"""Long gaps in a period mix (``gaps``; 2027-01-02)."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import numpy as np

from tma2.regress import period_data as pd

G = {"fraction": 0.5, "two_gaps": 0.4, "gap_s": {"min": 300, "max": 3600}, "period_min_s": 600}


def _mix(g: dict[str, Any] | None) -> pd.Mix:
    return SimpleNamespace(raw={} if g is None else {"gaps": g}, dt=5.0)  # type: ignore[return-value]


def test_no_gaps_without_the_key() -> None:
    seeds = np.arange(50, dtype=np.uint64)
    assert all(not x for x in pd.gap_rows(_mix(None), seeds, np.full(50, 1440)))


def test_gaps_keep_observed_periods() -> None:
    n = 4000
    seeds = np.arange(n, dtype=np.uint64) * np.uint64(7919)
    rows = 240 + (np.arange(n) * 37) % 1201
    out = pd.gap_rows(_mix(G), seeds, rows)
    with_gap = sum(bool(x) for x in out)
    assert 0.35 * n < with_gap < 0.55 * n  # half, less the periods too short for a gap
    two = sum(len(x) == 2 for x in out)
    assert 0.2 * with_gap < two < 0.45 * with_gap
    longest = 0
    for spans, r in zip(out, rows, strict=True):
        at = 0
        for a, e in spans:
            assert a - at >= 120  # an observed period of at least 10 minutes before each gap
            assert 60 <= e - a <= 720
            longest = max(longest, e - a)
            at = e
        if spans:
            assert r - at >= 120  # and after the last
    assert longest > 600
    assert out == pd.gap_rows(_mix(G), seeds, rows)  # a pure function of the seeds


def test_short_period_gets_fewer_gaps() -> None:
    g = dict(G, fraction=1.0, two_gaps=1.0)
    seeds = np.arange(200, dtype=np.uint64)
    assert all(not x for x in pd.gap_rows(_mix(g), seeds, np.full(200, 299)))
    assert all(len(x) == 1 for x in pd.gap_rows(_mix(g), seeds, np.full(200, 400)))
    assert all(len(x) == 2 for x in pd.gap_rows(_mix(g), seeds, np.full(200, 1440)))
