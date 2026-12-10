"""The AIS-fitted smoother (overnight 2026-12-09): fit recovers a known mixture; the smoother
keeps a true constant-velocity track on noise-free bearings and improves a perturbed start."""

from typing import Any

import numpy as np

from tma2.timelate.aissmooth import Params, fit, smooth


def test_fit_recovers_mixture() -> None:
    rng = np.random.default_rng(0)
    p, n, dt, w = 2000, 1441, 5.0, 12
    q1, q2, pm = 1e-6, 1e-3, 0.05
    # velocity as a random walk whose 60-s windows switch intensity
    nw = (n - 1) // w
    man = rng.random((p, nw)) < pm
    q = np.where(man, q2, q1)
    steps = rng.normal(size=(p, nw, 2)) * np.sqrt(q * w * dt)[..., None]
    v = np.concatenate([np.zeros((p, 1, 2)), np.cumsum(steps, axis=1)], axis=1) + [3.0, 4.0]
    vv = np.repeat(v, w, axis=1)[:, :n]
    if vv.shape[1] < n:
        vv = np.concatenate([vv, np.repeat(vv[:, -1:], n - vv.shape[1], axis=1)], axis=1)
    tracks = np.zeros((p, n, 4))
    tracks[:, :, 2] = np.arctan2(vv[..., 0], vv[..., 1])
    tracks[:, :, 3] = np.hypot(vv[..., 0], vv[..., 1])
    f = fit(tracks, dt=dt, window_s=60.0)
    assert abs(np.log(f.q_quiet / q1)) < 0.2
    assert abs(np.log(f.q_man / q2)) < 0.2
    assert abs(f.p_man - pm) < 0.01


def _problem(noise: float) -> tuple[tuple[Any, ...], np.ndarray]:
    t = np.arange(0, 7200.1, 5.0)
    ox = np.where(t < 3600, 0.0, 5.0 * (t - 3600))
    oy = np.where(t < 3600, 5.0 * t, 5.0 * 3600)
    tx, ty = 12000 + 3.0 * t, 9000 - 2.0 * t
    rng = np.random.default_rng(1)
    z = np.arctan2(tx - ox, ty - oy) + noise * rng.normal(size=t.size)
    truth = np.column_stack([tx, ty, np.full(t.size, 3.0), np.full(t.size, -2.0)])
    return (t, ox, oy, z, np.ones(t.size, bool), np.deg2rad(1.0)), truth


def test_truth_is_a_fixed_point_without_noise() -> None:
    pb, truth = _problem(0.0)
    p = Params(q_quiet=1e-6, q_man=1e-3, p_man=0.05)
    xs, _ = smooth(pb, truth, p)
    rng = np.hypot(truth[:, 0] - pb[1], truth[:, 1] - pb[2])
    est = np.hypot(xs[:, 0] - pb[1], xs[:, 1] - pb[2])
    assert np.max(np.abs(est - rng) / rng) < 1e-3


def test_noisy_start_moves_towards_truth() -> None:
    pb, truth = _problem(np.deg2rad(1.0))
    start = truth.copy()
    start[:, 0:2] = np.column_stack([pb[1], pb[2]]) + 1.15 * (
        truth[:, 0:2] - np.column_stack([pb[1], pb[2]])
    )
    start[:, 2:] *= 1.15
    p = Params(q_quiet=1e-6, q_man=1e-3, p_man=0.05)
    xs, _ = smooth(pb, start, p)
    rng = np.hypot(truth[:, 0] - pb[1], truth[:, 1] - pb[2])
    e0 = np.median(np.abs(np.hypot(start[:, 0] - pb[1], start[:, 1] - pb[2]) - rng) / rng)
    e1 = np.median(np.abs(np.hypot(xs[:, 0] - pb[1], xs[:, 1] - pb[2]) - rng) / rng)
    assert e1 < 0.3 * e0
