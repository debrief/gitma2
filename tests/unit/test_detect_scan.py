"""Spec 040 E2: the linearised split scan (detect/scan.py)."""

from __future__ import annotations

import inspect

import numpy as np

from tma2.detect import scan as sc
from tma2.references.classical import BearingData


def _engagement(seed: int, step_at: float | None = None, n: int = 360) -> BearingData:
    """A target on a steady course (or with a velocity step at ``step_at`` seconds) seen from an
    ownship that zigs once, with white 1 degree errors."""
    rng = np.random.default_rng(seed)
    t = np.arange(n) * 10.0
    ovx = np.where(t < 1500, 4.0, -3.0)
    ovy = np.where(t < 1500, 2.0, 4.0)
    ox, oy = np.cumsum(ovx) * 10.0, np.cumsum(ovy) * 10.0
    tx, ty = 9000.0 - 3.0 * t, 7000.0 + 1.0 * t
    if step_at is not None:
        h = np.maximum(t - step_at, 0.0)
        tx, ty = tx + 5.0 * h, ty - 4.0 * h
    sigma = np.deg2rad(1.0)
    z = np.arctan2(tx - ox, ty - oy) + rng.normal(0.0, sigma, n)
    return BearingData(t, ox, oy, z, np.ones(n, dtype=np.uint8), 150, sigma, seed)


def test_null_is_chi_square_like_on_held_course() -> None:
    mx = [sc.scan(_engagement(s)).maximum for s in range(40)]  # type: ignore[union-attr]
    assert 2.0 < float(np.median(mx)) < 9.0 and float(np.quantile(mx, 0.95)) < 25.0


def test_a_velocity_step_is_found_near_its_time() -> None:
    s = sc.scan(_engagement(1, step_at=2100.0))
    assert s is not None and s.maximum > 100.0
    assert abs(s.best_time_s - 2100.0) <= 180.0
    assert s.time_s[0] >= sc.MARGIN_S and s.time_s[-1] <= 3590.0 - sc.MARGIN_S


def test_editing_removes_wild_bearings_from_the_null() -> None:
    d = _engagement(2)
    z = d.z.copy()
    z[[40, 41, 200, 310]] += np.deg2rad(15.0)
    wild = BearingData(d.t, d.ox, d.oy, z, d.valid, d.zig_index, d.sigma, d.index)
    plain, edited = sc.scan(wild), sc.scan(wild, edit=True)
    assert plain is not None and edited is not None
    assert edited.maximum < plain.maximum and edited.bearings <= plain.bearings - 3


def test_window_and_dropped_rows() -> None:
    d = _engagement(3)
    w = sc.window(d, d.n - 1, 120)
    assert w.n == 120 and w.t[-1] == d.t[-1]
    course = np.where(d.t < 1500, 1.1, -0.6)
    lost = sc.ownship_turn_mask(course, 10.0)
    assert lost.sum() == 13 and lost[150] and lost[162] and not lost[163] and not lost[149]
    s = sc.scan(d, drop=lost)
    assert s is not None and s.bearings == d.n - 13
    assert sc.scan(sc.window(d, 20, None)) is None  # too few bearings and no room for a split


def test_truth_isolation() -> None:
    """The scan's interface carries no truth: time, ownship's track, bearings, validity, the
    stated sd, and nothing else; and it does not read the fields a segmenter must not use."""
    assert list(inspect.signature(sc.scan).parameters) == ["d", "edit", "drop"]
    d = _engagement(4, step_at=2000.0)
    other = BearingData(d.t, d.ox, d.oy, d.z, d.valid, 0, d.sigma, 999)  # zig index, identity
    a, b = sc.scan(d), sc.scan(other)
    assert a is not None and b is not None and np.array_equal(a.stat, b.stat)
    src = inspect.getsource(sc)
    assert "manoeuvres" not in src and "mismatch" not in src and "tgt" not in src
