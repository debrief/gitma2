"""Spec 040 E3: the rules that alter the true structure, and the bounded solve."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
import torch

from tma2.headroom.variants import L_MIN, BoundedLayer, alter, check_times, set_checks

MS = [
    {"start_index": 100, "end_index": 112, "kind": "course"},
    {"start_index": 200, "end_index": 206, "kind": "speed"},
]


def _spans(ms: list[dict]) -> list[tuple[int, int]]:  # type: ignore[type-arg]
    return [(m["start_index"], m["end_index"]) for m in ms]


def test_no_variant_is_the_truth() -> None:
    out, clipped = alter(MS, 400, 10.0, {}, 3)
    assert out == MS and out is not MS and clipped == 0


def test_shift_and_length() -> None:
    out, clipped = alter(MS, 400, 10.0, {"shift_s": 120}, 3)
    assert _spans(out) == [(112, 124), (212, 218)] and clipped == 0
    out, _ = alter(MS, 400, 10.0, {"shift_s": -60}, 3)
    assert _spans(out) == [(94, 106), (194, 200)]
    out, _ = alter(MS, 400, 10.0, {"len_s": 240}, 3)
    assert _spans(out) == [(94, 118), (191, 215)]  # the true midpoints, 24 rows long
    assert out[0]["kind"] == "course"


def test_jitter_is_seeded_per_scenario() -> None:
    a, _ = alter(MS, 400, 10.0, {"jitter_s": 60, "seed": 1}, 3)
    b, _ = alter(MS, 400, 10.0, {"jitter_s": 60, "seed": 1}, 3)
    c, _ = alter(MS, 400, 10.0, {"jitter_s": 60, "seed": 1}, 4)
    assert a == b and a != c
    assert all(e - s == t1 - t0 for (s, e), (t0, t1) in zip(_spans(a), _spans(MS), strict=True))


def test_edges_are_clipped_and_counted() -> None:
    close = [
        {"start_index": 100, "end_index": 110, "kind": "course"},
        {"start_index": 145, "end_index": 150, "kind": "course"},
    ]
    out, clipped = alter(close, 400, 10.0, {"len_s": 600}, 0)  # 60 rows each: they would overlap
    (a0, b0), (a1, b1) = _spans(out)
    assert b0 - a0 == 60 and a1 - b0 >= L_MIN and clipped == 1
    out, clipped = alter(MS, 220, 10.0, {"shift_s": 240}, 0)  # the second runs off the window
    assert _spans(out)[1][1] <= 219 and _spans(out)[1][0] < _spans(out)[1][1] and clipped == 1
    out, clipped = alter(MS, 400, 10.0, {"shift_s": -2000}, 0)
    assert _spans(out)[0][0] >= 1 and clipped == 2


def test_detectable_only() -> None:
    out, _ = alter(MS, 400, 10.0, {"min_cost": 25}, 0, [30.0, 4.0])
    assert _spans(out) == [(100, 112)]
    with pytest.raises(ValueError):
        alter(MS, 400, 10.0, {"min_cost": 25}, 0, [30.0])
    with pytest.raises(ValueError):
        alter(MS, 400, 10.0, {"stretch": 2}, 0)


def test_bounded_layer_leaves_an_in_bounds_solve_alone(man2_pack: Path) -> None:
    """With limits no solution reaches, the bounded solve equals the unbounded one; with a
    tight speed ceiling the fitted speed at the row comes down to it."""
    from tma2.headroom.estimators import RobustSettings, estimate
    from tma2.headroom.gls import WhitenedLayer
    from tma2.references.classical import bearing_data_from_arrays
    from tma2.segment.score import g5_rows, iter_selected
    from tma2.segment.score import oracle as oracle_inputs

    torch.set_default_dtype(torch.float64)
    try:
        for j, m, own, _tgt, obs in iter_selected(man2_pack, 0, 4):
            d = bearing_data_from_arrays(m, own, obs)
            ks = g5_rows(m, d.n)
            inp = oracle_inputs(j, m, d, ks[-1]) if ks else None
            if inp is not None:
                break
        assert inp is not None
        items = [(d, ks[-1], inp)]
        assert check_times(d, ks[-1], inp)[0] == float(d.t[ks[-1]])
        plain, _ = estimate(WhitenedLayer(knots=12), items, "robust", d.n, None, RobustSettings())
        layer = BoundedLayer(knots=12)
        set_checks(layer, items)
        same, _ = estimate(layer, items, "robust", d.n, None, RobustSettings())
        assert np.allclose(same.state.numpy(), plain.state.numpy(), rtol=1e-5, atol=1e-4)
        sp = float(plain.speed[0])
        layer.speed = (0.01, 0.5 * sp)
        low, _ = estimate(layer, items, "robust", d.n, None, RobustSettings())
        assert float(low.speed[0]) < 0.6 * sp
        # the floor too (panel, review 2: its Jacobian once had the wrong sign and trapped the
        # solve): a floor above the fitted speed must raise the speed to it
        layer.speed = (1.3 * sp, 1e9)
        high, _ = estimate(layer, items, "robust", d.n, None, RobustSettings())
        assert 1.2 * sp < float(high.speed[0]) < 1.45 * sp
        rng = float(plain.range[0])
        layer.speed = (0.0, 1e9)
        r0 = float(np.hypot(d.ox[0] - plain.theta[0, 0], d.oy[0] - plain.theta[0, 1]))
        layer.range0 = (1.3 * r0, 1e12)
        far, _ = estimate(layer, items, "robust", d.n, None, RobustSettings())
        r1 = float(np.hypot(d.ox[0] - far.theta[0, 0], d.oy[0] - far.theta[0, 1]))
        assert r1 > 1.2 * r0 and np.isfinite(rng)
    finally:
        torch.set_default_dtype(torch.float32)
