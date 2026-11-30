"""Prior version 4 (spec 042): the evidence against a brute-force integral, and one test per
small repair that fails on version 3's behaviour and passes on version 4's."""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pytest

from tma2.timelate import evidence4
from tma2.timelate.arc import arc_states
from tma2.timelate.evidence4 import log_evidence4, log_factor, oracle_log_evidence
from tma2.timelate.prior import (
    REPAIRS,
    ManoeuvrePrior,
    _leg_tail,
    leg_tail_closed,
    log_prior,
    prior_residuals,
)
from tma2.timelate.retest import Problem, Structure, joint_fit, log_evidence

ROOT = Path(__file__).resolve().parents[2]
RANGES = json.loads((ROOT / "configs/timelate/tl-ranges.json").read_text())
P3 = ManoeuvrePrior.from_ranges(RANGES, 3)
P4 = ManoeuvrePrior.from_ranges(RANGES, 4)
TOL = 0.5  # nats; fixed in plan.md before the development run (version 3 misses by 1 to 3.5)
TH0 = np.array([8000.0, 12000.0, math.radians(250.0), 5.0])


def _problem(theta: np.ndarray, spans: np.ndarray, seed: int = 0) -> Problem:
    t = np.arange(0.0, 3601.0, 5.0)
    ox = np.where(t < 1800.0, 0.0, 4.0 * (t - 1800.0))
    oy = np.where(t < 1800.0, 4.0 * t, 7200.0)
    st = arc_states(theta, t, spans)
    sigma = math.radians(1.0)
    noise = np.random.default_rng(seed).normal(0.0, sigma, t.size)
    z = np.arctan2(st[:, 0] - ox, st[:, 1] - oy) + noise
    return (t, ox, oy, z, np.ones(t.size, dtype=bool), sigma)


def _fitted(
    changes: tuple[float, float], dur: float, kinds: tuple[bool, bool], prior: ManoeuvrePrior
) -> tuple[Problem, Structure, np.ndarray]:
    th = np.concatenate([TH0, [math.radians(changes[0]), changes[1]]])
    spans = np.array([[1500.0, 1500.0 + dur]])
    k = np.array([kinds])
    pb = _problem(th, spans)
    return pb, joint_fit(pb, th, spans, free_changes=k, prior=prior), k


# (turn °, speed change m/s, duration s, kinds, oracle grid): interior, at and beyond the
# angle's edge, at the duration floor, near the ceiling, a speed change and a combined one.
CASES = {
    "interior": ((60.0, 0.0), 120.0, (True, False), 61),
    "edge": ((31.0, 0.0), 60.0, (True, False), 61),
    "outside": ((25.0, 0.0), 60.0, (True, False), 61),
    "just-outside": ((29.0, 0.0), 60.0, (True, False), 61),
    "floor": ((2.0, 0.0), 10.0, (True, False), 61),
    "floor-5": ((5.0, 0.0), 15.0, (True, False), 61),
    "ceiling": ((40.0, 0.0), 880.0, (True, False), 61),
    "speed": ((0.0, 2.0), 100.0, (False, True), 61),
    "both": ((40.0, -1.5), 100.0, (True, True), 25),
}


@pytest.mark.parametrize("name", sorted(CASES))
def test_version4_agrees_with_brute_force(name: str) -> None:
    changes, dur, kinds, n = CASES[name]
    pb, g, k = _fitted(changes, dur, kinds, P4)
    v4 = log_evidence4(pb, g, k, P4)["total"]
    oracle = oracle_log_evidence(pb, g, k, P4, n=n)["total"]
    assert abs(v4 - oracle) < TOL, (v4, oracle)


def test_no_manoeuvre_agrees_with_brute_force() -> None:
    pb = _problem(TH0, np.zeros((0, 2)))
    k0 = np.zeros((0, 2), dtype=bool)
    g = joint_fit(pb, TH0, np.zeros((0, 2)), prior=P4)
    v4 = log_evidence4(pb, g, k0, P4)["total"]
    assert abs(v4 - oracle_log_evidence(pb, g, k0, P4)["total"]) < 1e-9


def test_version3_misses_where_the_panel_said() -> None:
    """At the floor version 3 over-credits; just outside an edge it under-credits."""
    errs = {}
    for name in ("floor-5", "outside", "interior"):
        changes, dur, kinds, n = CASES[name]
        pb, g, k = _fitted(changes, dur, kinds, P4)
        oracle = oracle_log_evidence(pb, g, k, P4, n=n)["total"]
        errs[name] = log_evidence(pb, g, k, P3)["total"] - oracle
    assert errs["floor-5"] > 0.8
    assert errs["outside"] < -0.5
    assert abs(errs["interior"]) < TOL


def test_reference_precision_divides_out(monkeypatch: pytest.MonkeyPatch) -> None:
    """q is added to the expansion and divided out inside the integral: scaling it moves the
    evidence by quadrature error only."""
    changes, dur, kinds, _n = CASES["edge"]
    pb, g, k = _fitted(changes, dur, kinds, P4)
    base = log_evidence4(pb, g, k, P4)["total"]
    orig = evidence4._reference_precision
    monkeypatch.setattr(evidence4, "_reference_precision", lambda *a: 4.0 * orig(*a))
    assert abs(log_evidence4(pb, g, k, P4)["total"] - base) < 0.05


# --- the small repairs -------------------------------------------------------------------


def test_leg_tail_closed_form() -> None:
    """Version 3's numerical tail is 0 for periods of 5,868 s or more."""
    for g in (0.0, 200.0, 1500.0, 4000.0, 7200.0):
        u = np.linspace(g, g + 20_000.0, 400_001)
        sf = np.array([_sf(float(x)) for x in u])
        num = float(np.sum(0.5 * (sf[1:] + sf[:-1]) * np.diff(u)))
        assert leg_tail_closed(P4, g) == pytest.approx(num, rel=1e-5, abs=1e-9)
    assert _leg_tail(P3, 7200.0) == 0.0
    k0 = np.zeros((0, 2), dtype=bool)
    legs3 = log_prior(P3, TH0, np.zeros((0, 2)), k0, 7200.0, 15000.0)["legs"]
    legs4 = log_prior(P4, TH0, np.zeros((0, 2)), k0, 7200.0, 15000.0)["legs"]
    assert legs3 < -600.0 and -60.0 < legs4 < -20.0


def _sf(u: float) -> float:
    from tma2.timelate.prior import _leg_sf

    return _leg_sf(P4, u)


def test_combined_duration_is_the_longer() -> None:
    """A combined manoeuvre's duration density is that of max(|a| / ω, |b| / α) as the
    generator draws it (Monte Carlo); version 3 used the turn's alone."""
    rng = np.random.default_rng(1)
    a, b = math.radians(40.0), 2.5
    om = _soft_uniform(rng, P4.turn_rate, 400_000)
    al = _soft_uniform(rng, P4.acc, 400_000)
    d = np.maximum(a / om, b / al)
    hist, edges = np.histogram(d, bins=60, range=(40.0, 260.0), density=False)
    mid = 0.5 * (edges[1:] + edges[:-1])
    mc = hist / (d.size * np.diff(edges))
    lf4 = log_factor(P4, True, True, np.array(a), np.array(b), mid, 6.0, 1.0)
    lf3 = log_factor(_without(P4, "both"), True, True, np.array(a), np.array(b), mid, 6.0, 1.0)
    const = math.log(P4.w_both) + math.log(0.5) * 2  # signs; sizes inside their supports
    const += float(evidence4._su_log(np.array(a), *P4.angle))
    const += float(evidence4._su_log(np.array(b), *P4.dv))
    ok = mc > 2e-3
    assert np.allclose(np.exp(lf4 - const)[ok], mc[ok], rtol=0.1)
    assert not np.allclose(np.exp(lf3 - const)[ok], mc[ok], rtol=0.1)


def _soft_uniform(rng: np.random.Generator, r: tuple[float, float], n: int) -> np.ndarray:
    """Draws from ``prior.log_soft_uniform``'s density: uniform on [lo, hi] with half-normal
    shoulders of sd (hi − lo) / 10."""
    lo, hi = r
    s = (hi - lo) / 10.0
    inside = rng.random(n) < (hi - lo) / ((hi - lo) + s * math.sqrt(2.0 * math.pi))
    tail = np.abs(rng.normal(0.0, s, n))
    up = rng.random(n) < 0.5
    out = np.where(up, hi + tail, lo - tail)
    out = np.where(inside, rng.uniform(lo, hi, n), out)
    return np.maximum(out, 1e-9)


def _without(p: ManoeuvrePrior, fix: str) -> ManoeuvrePrior:
    from dataclasses import replace

    return replace(p, repairs=p.repairs - {fix})


def test_combined_acceleration_bounded() -> None:
    th = np.concatenate([TH0, [math.radians(40.0), 3.0]])
    spans = np.array([[1500.0, 1510.0]])  # 0.3 m/s², six times the generator's largest
    k = np.array([[True, True]])
    r3 = prior_residuals(P3, th, spans, k)
    r4 = prior_residuals(P4, th, spans, k)
    assert r3[4] == 0.0 and r4[4] > 50.0


def test_speed_sign_follows_the_generator() -> None:
    """Near the top of the speed range an increase that would leave it is almost never drawn:
    the generator flips that sign. Version 3 gave either sign ½."""
    v0, b, d = P4.speed[1] - 0.2, np.array([3.0]), np.array([100.0])

    def ratio(p: ManoeuvrePrior) -> float:
        up = log_factor(p, False, True, np.zeros(1), b, d, v0, 1.0)
        down = log_factor(p, False, True, np.zeros(1), b, d, v0, -1.0)
        return math.exp(float(down[0] - up[0]))

    assert ratio(P4) > 50.0
    assert ratio(_without(P4, "speed")) == pytest.approx(1.0)


def test_short_interior_leg_keeps_curvature() -> None:
    """Just under the minimum the Gauss–Newton curvature of the leg's residuals equals the
    density's (1 / s²); version 3's single residual has slope 0 there and loses it."""
    s = P4.leg_min / 10.0
    th = np.concatenate([TH0, [0.5, 0.0, 0.5, 0.0]])
    k = np.array([[True, False], [True, False]])
    for p, keeps in ((P3, False), (P4, True)):

        def leg_rows(g: float, p: ManoeuvrePrior = p) -> np.ndarray:
            spans = np.array([[1000.0, 1060.0], [1060.0 + g, 1120.0 + g]])
            r = prior_residuals(p, th, spans, k)
            return r[11:]  # the interior leg's rows

        g0, h = P4.leg_min - 1.0, 1e-3
        jac = (leg_rows(g0 + h) - leg_rows(g0 - h)) / (2 * h)
        gn = float(jac @ jac)
        assert (abs(gn - 1.0 / s**2) < 0.05 / s**2) is keeps


def test_repair_switches() -> None:
    assert P4.repairs == REPAIRS
    assert P3.repairs == frozenset()
    with pytest.raises(ValueError):
        ManoeuvrePrior.from_ranges(RANGES, 3, repairs={"tail"})
    with pytest.raises(ValueError):
        ManoeuvrePrior.from_ranges(RANGES, 4, repairs={"both"})
    only_tail = ManoeuvrePrior.from_ranges(RANGES, 4, repairs={"tail"})
    pb, g, k = _fitted((60.0, 0.0), 120.0, (True, False), only_tail)
    # without "quad" the evidence is version 3's (the tail does not reach a one-turn history)
    assert log_evidence(pb, g, k, only_tail)["total"] == pytest.approx(
        log_evidence(pb, g, k, P3)["total"]
    )
