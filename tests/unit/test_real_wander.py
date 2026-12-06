"""Spec 052 T004: the wander twin and the wander bank."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from tma2.long.sim import H
from tma2.real import engage, wander
from tma2.real.engage import _fine

from .test_real_engage import _cfg, _period

ROOT = Path(__file__).resolve().parents[2]


def _zero() -> np.ndarray:
    z = np.zeros((241, 2), dtype=np.float32)
    z[:, 1] = 1.0
    return z


def test_zero_wander_is_the_annex_b_twin() -> None:
    cfg, R = _cfg()
    _real, twin = engage.engage(_period(), 3, 348, cfg, R)
    w = wander.wander_twin(_period(), 3, 348, cfg, R, row=(_zero(), 1.0))
    assert np.array_equal(w.own, twin.own)
    assert np.array_equal(w.tgt, twin.tgt)
    assert np.array_equal(w.obs, twin.obs)
    assert w.meta["manoeuvres"] == twin.meta["manoeuvres"]
    assert w.meta["parameters"] == twin.meta["parameters"]
    assert w.meta["kind"] == "wander"


def test_wander_adds_the_drawn_deviation() -> None:
    cfg, R = _cfg()
    _real, twin = engage.engage(_period(), 3, 348, cfg, R)
    dev = _zero()
    tb = np.arange(241) * 30.0
    dev[:, 0] = np.radians(10.0) * np.sin(tb / 1800.0)
    dev[:, 1] = 1.0 + 0.05 * np.sin(tb / 2400.0)
    w = wander.wander_twin(_period(), 3, 348, cfg, R, row=(dev, -1.0))
    t = twin.tgt[:, 0]
    dc = np.angle(np.exp(1j * (w.tgt[:, 3] - twin.tgt[:, 3])))
    np.testing.assert_allclose(dc, -np.interp(t, tb, dev[:, 0]), atol=1e-9)
    np.testing.assert_allclose(w.tgt[:, 4] / twin.tgt[:, 4], np.interp(t, tb, dev[:, 1]), rtol=1e-9)
    assert not np.allclose(w.tgt[:, 1:3], twin.tgt[:, 1:3])
    np.testing.assert_allclose(w.tgt[0, 1:3], twin.tgt[0, 1:3])  # same start


def test_bank_digest_and_draws() -> None:
    bank, d = wander.load_bank(str(ROOT / "real/wander/bank.npy"))
    info = json.loads((ROOT / "real/wander/bank.json").read_text())
    assert d == info["array_sha256"] and list(bank.shape) == info["shape"]
    np.testing.assert_array_equal(bank[:, 0, 0], 0.0)  # deviations start at zero
    np.testing.assert_allclose(bank[:, 0, 1], 1.0)
    rows = [wander.draw(396, i, bank.shape[0]) for i in range(400)]
    assert rows == [wander.draw(396, i, bank.shape[0]) for i in range(400)]  # seeded
    assert len({j for j, _ in rows}) > 200
    assert {s for _, s in rows} == {1.0, -1.0}


def test_on_grid_matches_the_fine_grid() -> None:
    n = int(round(7200.0 / H)) + 1
    s = np.arange(241, dtype=np.float32)
    g = wander.on_grid(s, n)
    assert g.shape == (n,) and g[0] == 0.0 and abs(g[-1] - 240.0) < 1e-9
    assert _fine(_period().tgt)[4] == n
