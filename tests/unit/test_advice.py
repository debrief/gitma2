"""Spec 047: the continuation simulator and the advice's scores."""

from __future__ import annotations

import math

import numpy as np
import pytest

from tma2.timelate.advice import (
    Leg,
    continue_period,
    leg_scores,
    menu,
    noise,
    ownship_leg,
)
from tma2.timelate.periods import Period


def _period(n: int = 400, first: int = 20, rows: int = 200) -> Period:
    dt = 5.0
    t = np.arange(n) * dt
    own = np.zeros((n, 5))
    own[:, 0] = t
    own[:, 2] = 5.0 * t  # north at 5 m/s
    own[:, 4] = 5.0
    tgt = np.zeros((n, 5))
    tgt[:, 0] = t
    tgt[:, 1] = 8000.0 - 3.0 * t  # west at 3 m/s from 8 km east
    tgt[:, 2] = 6000.0
    tgt[:, 3] = 1.5 * math.pi
    tgt[:, 4] = 3.0
    obs = np.zeros((n, 3))
    obs[:, 0] = t
    obs[:, 1] = np.mod(np.arctan2(tgt[:, 1] - own[:, 1], tgt[:, 2] - own[:, 2]), 2 * np.pi)
    obs[:, 2] = 1.0
    obs[::17, 2] = 0.0  # a dropout pattern
    meta = {
        "seed": "12345",
        "parameters": {
            "ownship_turn_rate_rad_s": 0.035,
            "noise_sigma_rad": math.radians(1.0),
            "dt_s": 5,
        },
    }
    return Period(0, meta, own, tgt, obs, first, rows, dt)


def test_hold_is_a_straight_line() -> None:
    o = ownship_leg(0.0, 0.0, 0.3, 5.0, 0.035, 0.0, 5.0, 10)
    assert np.allclose(o[:, 1], 5.0 * math.sin(0.3) * o[:, 0])
    assert np.allclose(o[:, 2], 5.0 * math.cos(0.3) * o[:, 0])
    assert np.allclose(o[:, 3], 0.3)


@pytest.mark.parametrize("delta", [math.radians(90.0), math.radians(-60.0)])
def test_turn_keeps_speed_and_ends_on_course(delta: float) -> None:
    o = ownship_leg(100.0, -50.0, 1.0, 6.0, 0.035, delta, 5.0, 120)
    step = np.hypot(np.diff(o[:, 1]), np.diff(o[:, 2])) / 5.0
    assert np.all(step <= 6.0 + 1e-9)
    assert np.allclose(step[-50:], 6.0)
    assert o[-1, 3] == pytest.approx((1.0 + delta) % (2 * math.pi))


def test_scripted_leg_keeps_ownship_and_noise_is_common() -> None:
    p = _period()
    d, n = 150, 100
    a = continue_period(p, d, Leg("scripted", None), n)
    b = continue_period(p, d, Leg("turn+90", math.radians(90.0)), n)
    k = p.first + d
    assert np.array_equal(a.own, p.own)
    assert np.array_equal(a.obs[:k], p.obs[:k]) and np.array_equal(b.obs[:k], p.obs[:k])
    assert a.rows == d + n
    z = noise(p, p.own.shape[0])[k : k + n]
    sigma = p.meta["parameters"]["noise_sigma_rad"]
    keep = p.obs[k : k + n, 2] != 0
    for c in (a, b):
        sl = slice(k, k + n)
        true = np.arctan2(c.tgt[sl, 1] - c.own[sl, 1], c.tgt[sl, 2] - c.own[sl, 2])
        resid = (c.obs[sl, 1] - true - sigma * z + np.pi) % (2 * np.pi) - np.pi
        assert np.allclose(resid[keep], 0.0, atol=1e-9)
        assert np.all(c.obs[sl, 1][~keep] == 0.0)
    assert b.meta["ownship_turns"][-1][0] == k


def test_scores_symmetric_and_zero_for_identical_candidates() -> None:
    p = _period()
    d = 150
    a = p.first
    st = np.stack([p.tgt[a : a + d, 1], p.tgt[a : a + d, 2], np.full(d, -3.0), np.zeros(d)], axis=1)
    other = st.copy()
    other[:, :2] = p.own[a : a + d, 1:3] + 0.8 * (st[:, :2] - p.own[a : a + d, 1:3])
    legs = menu(hold=True)
    s1 = leg_scores(p, d, [st, st, other], np.array([0.0, 0.5, 0.5]), legs, 100)
    s2 = leg_scores(p, d, [st, other, st], np.array([0.0, 0.5, 0.5]), legs, 100)
    for lg in legs:
        assert s1[lg.name]["between"] == pytest.approx(s2[lg.name]["between"])
    same = leg_scores(p, d, [st, st, st], np.array([0.0, 0.5, 0.5]), legs, 100)
    assert all(v["between"] == 0.0 for v in same.values())
    # a range ghost is indistinguishable while the ownship holds course
    assert same["hold"]["ghost"] == pytest.approx(0.0, abs=1e-12)
    assert max(v["ghost"] for v in same.values()) > 1.0
