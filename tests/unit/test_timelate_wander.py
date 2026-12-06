"""Spec 052 T005: ``ctl-w``'s wander likelihood (the whitener, the bearing map, the swap)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from tma2.timelate import retest, wander

ROOT = Path(__file__).resolve().parents[2]


def _problem(n: int = 721, dt: float = 10.0) -> tuple[retest.Problem, np.ndarray]:
    t = np.arange(n) * dt
    ox = 4.0 * t * np.sin(0.3) + 300 * np.sin(t / 900.0)
    oy = 4.0 * t * np.cos(0.3)
    c, s = 1.9, 6.0
    x = 12_000.0 + s * np.sin(c) * t
    y = 5_000.0 + s * np.cos(c) * t
    ref = np.stack([x, y, np.full(n, s * np.sin(c)), np.full(n, s * np.cos(c))], axis=1)
    z = np.arctan2(x - ox, y - oy)
    v = np.ones(n, dtype=bool)
    v[::7] = False
    return (t, ox, oy, z, v, 0.0175), ref


def test_whitened_cost_equals_the_dense_solve() -> None:
    pb, ref = _problem()
    model = wander.WanderModel(0.2, 6000.0, 0.08, 5000.0, k=0.7)
    b = wander.bearing_factor(pb, ref, model)
    sigma = pb[5]
    w = wander.Whitener.of(b, sigma)
    rng = np.random.default_rng(1)
    r = np.asarray(rng.normal(0, 0.03, b.shape[0]), dtype=np.float64)
    dense = sigma**2 * np.eye(b.shape[0]) + b @ b.T
    want = float(r @ np.linalg.solve(dense, r))
    got = float(np.sum(w(np.asarray(r / sigma)) ** 2))
    assert got == pytest.approx(want, rel=1e-6)
    _sign, logdet = np.linalg.slogdet(dense)
    assert w.logdet(sigma) == pytest.approx(logdet, rel=1e-6)
    assert np.all(np.linalg.eigvalsh(dense) > 0)


def test_the_bearing_map_is_the_linearised_geometry() -> None:
    """A small course deviation on the grid, integrated into positions, moves the bearings by
    W_c δc to first order; the same for a relative speed deviation."""
    pb, ref = _problem()
    t, ox, oy, z, v, _s = pb
    wc, ws, grid = wander.bearing_maps(pb, ref)
    rng = np.random.default_rng(2)
    for which, w in (("course", wc), ("speed", ws)):
        dev = 1e-4 * np.cumsum(rng.normal(0, 1, grid.size))
        cell = np.minimum((t // wander.GRID_S).astype(int), grid.size - 1)
        c0 = np.arctan2(ref[0, 2], ref[0, 3])
        s0 = float(np.hypot(ref[0, 2], ref[0, 3]))
        c = c0 + (dev[cell] if which == "course" else 0.0)
        s = s0 * (1.0 + (dev[cell] if which == "speed" else 0.0))
        dt = np.diff(t, prepend=0.0)
        # positions from the deviation acting over each cell (left rectangle, as the map)
        vx = np.concatenate([[0.0], (s * np.sin(c))[:-1]])
        vy = np.concatenate([[0.0], (s * np.cos(c))[:-1]])
        x = ref[0, 0] + np.cumsum(vx * dt)
        y = ref[0, 1] + np.cumsum(vy * dt)
        db = np.angle(np.exp(1j * (np.arctan2(x - ox, y - oy) - z)))[v]
        pred = w @ dev
        assert np.max(np.abs(db - pred)) < 0.02 * np.max(np.abs(pred)) + 1e-7, which


def test_the_swap_is_restored_even_after_an_error() -> None:
    plain = retest._resid
    w = wander.Whitener(np.zeros((3, 0)), np.zeros(0), np.zeros(0), 3)
    with pytest.raises(RuntimeError), wander.whitened(w):
        assert retest._resid is not plain
        raise RuntimeError
    assert retest._resid is plain


def test_a_whitener_refuses_another_problem() -> None:
    w = wander.Whitener(np.zeros((3, 0)), np.zeros(0), np.zeros(0), 3)
    with pytest.raises(ValueError):
        w(np.zeros(4))


def test_the_model_reads_the_bank() -> None:
    m = wander.WanderModel.from_bank(ROOT / "real/wander/bank.json", k=2.0)
    assert m.k == 2.0 and 0.05 < m.course_sd_rad < 1.0 and m.course_t_s > 600


def test_wander_mean_follows_a_known_wander() -> None:
    """Bearings made by the linearised wander map from a known latent draw: the posterior-mean
    read-out moves the track towards the truth, and its bearing change matches B û."""
    pb, ref = _problem()
    t, ox, oy, _z, v, sigma = pb
    model = wander.WanderModel(0.2, 6000.0, 0.08, 5000.0, k=0.7)
    b, fc, fs, grid = wander.factors(pb, ref, model)
    rng = np.random.default_rng(3)
    u = np.asarray(rng.normal(size=b.shape[1]), dtype=np.float64)
    dc, ds = fc @ u[: fc.shape[1]], fs @ u[fc.shape[1] :]
    gx, gy = np.interp(grid, t, ref[:, 2]), np.interp(grid, t, ref[:, 3])
    vb, cb = np.hypot(gx, gy), np.arctan2(gx, gy)
    a = np.clip(t[:, None] - grid[None, :], 0.0, wander.GRID_S)
    tx = ref[:, 0] + a @ (vb * (dc * np.cos(cb) + ds * np.sin(cb)))
    ty = ref[:, 1] + a @ (vb * (-dc * np.sin(cb) + ds * np.cos(cb)))
    z = np.arctan2(tx - ox, ty - oy) + rng.normal(0, sigma, t.size)
    pz: retest.Problem = (t, ox, oy, z, v, sigma)
    out, info = wander.wander_mean(pz, ref, model, ref)
    before = np.hypot(ref[:, 0] - tx, ref[:, 1] - ty)
    after = np.hypot(out[:, 0] - tx, out[:, 1] - ty)
    assert np.median(after) < 0.8 * np.median(before)  # bearings see only the cross-line part
    assert info["max_shift_m"] > 0
    valid = v.astype(bool)
    zb = np.arctan2(out[valid, 0] - ox[valid], out[valid, 1] - oy[valid])
    z0 = np.arctan2(ref[valid, 0] - ox[valid], ref[valid, 1] - oy[valid])
    uhat = np.linalg.solve(
        sigma**2 * np.eye(b.shape[1]) + b.T @ b, b.T @ np.angle(np.exp(1j * (z[valid] - z0)))
    )
    lin = b @ uhat
    assert np.max(np.abs((zb - z0) - lin)) < 0.05 * np.max(np.abs(lin)) + 1e-4
