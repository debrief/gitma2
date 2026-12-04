"""Spec 045's error models inside ``ctl`` (``timelate.robust``, ``timelate.ctlr``): each part
reduces to ``ctl`` where its model says nothing is wrong, is a proper density, and its Laplace
evidence matches a brute-force integral on small cases (FR-005, SC-001)."""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pytest

from tma2.timelate.arc import arc_states
from tma2.timelate.carry import solve_ctl
from tma2.timelate.corr import edited, effective, estimate
from tma2.timelate.ctlr import solve_robust
from tma2.timelate.prior import ManoeuvrePrior
from tma2.timelate.retest import Problem, _jacobian, _pack, _resid, _unpack, joint_fit
from tma2.timelate.robust import (
    HUBER_C,
    _kalman_gains,
    build_noise,
    huber_log_z,
    huber_residual,
    legendre_basis,
    problem,
)

ROOT = Path(__file__).resolve().parents[2]
RANGES = json.loads((ROOT / "configs/timelate/tl-ranges.json").read_text())
BROAD = json.loads((ROOT / "configs/timelate/tl-broad.json").read_text())
SETTINGS = {"steps": 2, "max_manoeuvres": 2, "candidates": 5}
SIGMA = math.radians(1.0)
THETA = np.array([6000.0, 9000.0, math.radians(250.0), 5.0])


def _priors() -> dict[str, ManoeuvrePrior]:
    return {
        "v3": ManoeuvrePrior.from_ranges(RANGES, 3),
        "broad": ManoeuvrePrior.from_ranges(BROAD, 3),
    }


def _geometry(dt: float = 10.0, end: float = 1800.0) -> tuple[np.ndarray, ...]:
    t = np.arange(0.0, end + 1.0, dt)
    ox = np.where(t < 900.0, 0.0, 4.0 * (t - 900.0))
    oy = np.where(t < 900.0, 4.0 * t, 3600.0)
    st = arc_states(THETA, t, np.zeros((0, 2)))
    return t, ox, oy, np.arctan2(st[:, 0] - ox, st[:, 1] - oy)


def _ar(t: np.ndarray, share: float, tau: float, rng: np.random.Generator) -> np.ndarray:
    a = np.zeros(t.size)
    a[0] = rng.normal(0, math.sqrt(share))
    for i in range(1, t.size):
        r = math.exp(-(t[i] - t[i - 1]) / tau)
        a[i] = r * a[i - 1] + rng.normal(0, math.sqrt(share * (1 - r * r)))
    return a + rng.normal(0, math.sqrt(1 - share), t.size)


def _problem(noise: np.ndarray | None = None, seed: int = 3) -> Problem:
    t, ox, oy, b = _geometry()
    e = np.random.default_rng(seed).normal(0, 1, t.size) if noise is None else noise
    return (t, ox, oy, b + SIGMA * e, np.ones(t.size, dtype=bool), SIGMA)


def _cov(t: np.ndarray, share: float, tau: float) -> np.ndarray:
    out: np.ndarray = (1 - share) * np.eye(t.size) + share * np.exp(
        -np.abs(t[:, None] - t[None, :]) / tau
    )
    return out


# --- whitening ----------------------------------------------------------------------------


def test_whitening_is_the_covariance_cholesky() -> None:
    rng = np.random.default_rng(0)
    t = np.cumsum(rng.uniform(5.0, 40.0, 60))
    c = _cov(t, 0.6, 90.0)
    r = rng.normal(0, 1, t.size)
    noise = build_noise(t, 1.0, 0.6, 90.0)
    lchol = np.linalg.cholesky(c)
    assert np.allclose(noise.residuals(r), np.linalg.solve(lchol, r), atol=1e-10)
    assert noise.log_norm == pytest.approx(-0.5 * np.linalg.slogdet(c)[1], abs=1e-9)


def test_whitening_whitens_a_correlated_series() -> None:
    t = np.arange(0.0, 7200.0, 5.0)
    e = _ar(t, 0.5, 60.0, np.random.default_rng(1))
    w = build_noise(t, 1.0, 0.5, 60.0).residuals(e)

    def lag(x: np.ndarray) -> float:
        return float(np.corrcoef(x[1:], x[:-1])[0, 1])

    assert lag(e) > 0.3
    assert abs(lag(w)) < 0.06
    assert float(np.var(w)) == pytest.approx(1.0, abs=0.1)


def test_gains_are_white_without_share() -> None:
    phi, gain, root = _kalman_gains(np.full(9, 5.0), 0.0, 60.0)
    assert np.allclose(gain, 0.0) and np.allclose(root, 1.0)


def test_below_the_share_threshold_the_problem_is_ctls() -> None:
    pb = _problem()
    pe, _ = edited(pb)
    share, tau = estimate(pe)
    assert share < 0.2
    px, info = problem(pb, {"whiten"})
    assert info["model"] is None
    for a, b in zip(px, pe, strict=True):
        assert np.array_equal(np.asarray(a), np.asarray(b))


def test_above_the_threshold_whitening_replaces_the_widened_sd() -> None:
    t, ox, oy, b = _geometry(dt=5.0, end=3600.0)
    e = _ar(t, 0.5, 60.0, np.random.default_rng(2))
    pb = (t, ox, oy, b + SIGMA * e, np.ones(t.size, dtype=bool), SIGMA)
    px, info = problem(pb, {"whiten"})
    assert info["share"] >= 0.2 and info["model"]["share"] == info["share"]
    assert float(px[5]) == SIGMA  # the stated sd, not the widened one
    plain, _ = problem(pb, set())
    pe, _ = edited(pb)
    assert float(plain[5]) == float(effective(pe, info["share"], info["tau_s"])[5]) > SIGMA


# --- Huber ----------------------------------------------------------------------------------


def test_huber_is_a_normalised_density() -> None:
    r = np.linspace(-60.0, 60.0, 600_001)
    rho = 0.5 * huber_residual(r) ** 2
    total = float(np.trapezoid(np.exp(-rho - huber_log_z()), r))
    assert total == pytest.approx(1.0, abs=1e-6)


def test_huber_equals_gaussian_inside_c() -> None:
    r = np.linspace(-HUBER_C, HUBER_C, 101)
    assert np.array_equal(huber_residual(r), r)
    big = np.array([3.0, -7.5])
    rho = HUBER_C * np.abs(big) - 0.5 * HUBER_C**2
    assert np.allclose(0.5 * huber_residual(big) ** 2, rho)


def test_huber_on_clean_data_mostly_equals_ctl() -> None:
    pb = _problem()
    plain, _ = problem(pb, set())
    hub, _ = problem(pb, {"huber"})
    a = _resid(plain, THETA, np.zeros((0, 2)))
    b = _resid(hub, THETA, np.zeros((0, 2)))
    inside = np.abs(a) <= HUBER_C
    assert inside.mean() > 0.9
    assert np.array_equal(a[inside], b[inside])


# --- bias -----------------------------------------------------------------------------------


@pytest.mark.parametrize("whiten", [False, True])
def test_bias_is_the_exact_gaussian_marginal(whiten: bool) -> None:
    rng = np.random.default_rng(4)
    t = np.cumsum(rng.uniform(5.0, 20.0, 50))
    share, tau = (0.5, 80.0) if whiten else (0.0, 0.0)
    noise = build_noise(t, 1.0, share, tau, bias_sd=0.7)
    phi = legendre_basis(t)
    c = _cov(t, share, tau) if whiten else np.eye(t.size)
    m = c + 0.49 * phi @ phi.T
    r = rng.normal(0, 1, t.size)
    out = noise.residuals(r)
    assert out.size == t.size + 3
    assert float(out @ out) == pytest.approx(float(r @ np.linalg.solve(m, r)), rel=1e-9)
    assert noise.log_norm == pytest.approx(-0.5 * np.linalg.slogdet(m)[1], abs=1e-8)


def test_bias_estimate_is_near_zero_without_bias_and_finds_one() -> None:
    t, ox, oy, b = _geometry()
    e = np.random.default_rng(5).normal(0, SIGMA, t.size)
    noise = build_noise(t, SIGMA, bias_sd=math.radians(1.0))
    beta = noise.bias_estimate(e)
    sd = SIGMA / math.sqrt(t.size)  # roughly the constant term's posterior sd
    assert abs(beta[0]) < 4 * sd
    shift = noise.bias_estimate(e + math.radians(0.8))
    assert shift[0] == pytest.approx(beta[0] + math.radians(0.8), abs=0.02 * math.radians(0.8))


# --- the evidence against a brute-force integral ------------------------------------------


def _laplace_and_brute(pb: Problem, draws: int = 20_000) -> tuple[float, float]:
    """log ∫ exp(−½|r(θ)|² + noise) dθ over the four state parameters (no manoeuvre): by
    Laplace (as ``log_evidence`` forms it) and by importance sampling."""
    none = np.zeros((0, 2))
    fit = joint_fit(pb, THETA.copy(), none, iterations=60)
    x = _pack(fit.theta, none)

    def f(y: np.ndarray) -> np.ndarray:
        return _resid(pb, _unpack(y, 0)[0], none)

    r = f(x)
    jac = _jacobian(f, x, r, np.arange(4), 0)
    h = jac.T @ jac
    norm = float(getattr(pb[5], "log_norm", 0.0))
    lap = -0.5 * float(r @ r) + norm + 2.0 * math.log(2 * math.pi) - 0.5 * np.linalg.slogdet(h)[1]
    rng = np.random.default_rng(9)
    cov = 4.0 * np.linalg.inv(h)
    chol = np.linalg.cholesky(cov)
    ys = x + rng.normal(0, 1, (draws, 4)) @ chol.T
    logq = -0.5 * np.einsum("ij,ij->i", (ys - x) @ np.linalg.inv(cov), ys - x)
    logq -= 2.0 * math.log(2 * math.pi) + 0.5 * np.linalg.slogdet(cov)[1]
    ll = np.array([-0.5 * float(q @ q) for q in (f(y) for y in ys)]) + norm
    w = ll - logq
    brute = float(w.max() + math.log(np.mean(np.exp(w - w.max()))))
    return lap, brute


@pytest.mark.parametrize("parts", [{"huber"}, {"bias"}, {"whiten"}, {"whiten", "bias", "huber"}])
def test_evidence_matches_brute_force(parts: set[str]) -> None:
    t, ox, oy, b = _geometry(dt=5.0, end=1800.0)
    rng = np.random.default_rng(6)
    e = _ar(t, 0.5, 60.0, rng) if "whiten" in parts else rng.normal(0, 1, t.size)
    if "huber" in parts:
        hit = rng.random(t.size) < 0.05
        e[hit] += rng.normal(0, 4.0, int(hit.sum()))  # moderate outliers the editing keeps
    pb = (t, ox, oy, b + SIGMA * e, np.ones(t.size, dtype=bool), SIGMA)
    px, info = problem(pb, parts)
    assert info["model"] is not None
    lap, brute = _laplace_and_brute(px)
    assert lap == pytest.approx(brute, abs=0.5)


# --- the solver -----------------------------------------------------------------------------


def test_no_parts_is_ctl() -> None:
    pb = _problem()
    priors = _priors()
    nan = np.full((pb[0].size, 4), np.nan)
    a = solve_ctl(pb, priors, nan, np.zeros((0, 2)), SETTINGS)
    b = solve_robust(pb, priors, nan, np.zeros((0, 2)), SETTINGS)
    assert a is not None and b is not None
    assert np.array_equal(a[0], b[0]) and np.array_equal(a[1], b[1])
    assert b[2]["model"]["model"] is None and len(b[2]["path"]) >= 1


def test_whiten_on_white_data_is_ctl() -> None:
    pb = _problem()
    priors = _priors()
    nan = np.full((pb[0].size, 4), np.nan)
    a = solve_ctl(pb, priors, nan, np.zeros((0, 2)), SETTINGS)
    b = solve_robust(pb, priors, nan, np.zeros((0, 2)), SETTINGS, {"whiten"})
    assert a is not None and b is not None
    assert np.array_equal(a[0], b[0])


def test_every_part_solves_and_records() -> None:
    pb = _problem()
    priors = _priors()
    nan = np.full((pb[0].size, 4), np.nan)
    out = solve_robust(pb, priors, nan, np.zeros((0, 2)), SETTINGS, {"whiten", "bias", "huber"})
    assert out is not None and np.isfinite(out[0]).all()
    info = out[2]
    assert len(info["bias"]) == 3 and info["model"]["model"]["huber"] == HUBER_C
    assert all("noise" in p["parts"] for p in info["path"])
    assert len(info["path_states"]) == len(info["path"])


def test_offline_declaration_reproduces_the_solver() -> None:
    from tma2.timelate.study12 import declare

    pb = _problem()
    priors = _priors()
    nan = np.full((pb[0].size, 4), np.nan)
    for margin, quiet in ((1.0, 0.01), (0.5, 0.001), (5.0, 0.05)):
        out = solve_robust(pb, priors, nan, np.zeros((0, 2)), SETTINGS, {"huber"}, margin, quiet)
        assert out is not None
        assert declare(out[2]["path"], margin, quiet) == out[2]["declared"]
