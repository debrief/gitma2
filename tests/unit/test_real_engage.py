"""Spec 049 T009: a real period's engagement and its Annex B twin."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from tma2.real import engage, track

ROOT = Path(__file__).resolve().parents[2]


def _period() -> track.TrackPeriod:
    h = 5.0
    t = np.arange(0.0, 7205.0, h)
    c = np.where(t < 3000.0, 0.5, 0.5 + np.minimum((t - 3000.0) * np.radians(0.5), 1.0))
    v = np.full(len(t), 6.0)
    x = np.concatenate([[0.0], np.cumsum(v[1:] * np.sin(c[1:]) * h)])
    y = np.concatenate([[0.0], np.cumsum(v[1:] * np.cos(c[1:]) * h)])
    tgt = np.stack([t, x, y, c, v], axis=1)
    return track.TrackPeriod("d/1", "cargo", 0.0, tgt, tgt[::12, :3], 3.0)


def _cfg() -> tuple[dict[str, object], dict[str, object]]:
    cfg = json.loads((ROOT / "configs/real/engage.json").read_text())
    R = json.loads((ROOT / "configs/timelate/tl-ranges.json").read_text())
    return cfg, R


def test_real_and_twin_share_start_and_noise_draws() -> None:
    cfg, R = _cfg()
    real, twin = engage.engage(_period(), 3, 348, cfg, R)
    assert real.own.shape == twin.own.shape == (1441, 5)
    np.testing.assert_allclose(real.tgt[0, 1:3], twin.tgt[0, 1:3])
    np.testing.assert_allclose(real.own[0], twin.own[0])
    np.testing.assert_allclose(real.tgt[0, 3:5], twin.tgt[0, 3:5], atol=1e-9)
    assert np.array_equal(real.obs[:, 2], twin.obs[:, 2])  # same dropouts
    assert real.meta["kind"] == "real" and twin.meta["kind"] == "twin"
    assert len(real.meta["manoeuvres"]) == 1
    # the real target is the period's track, moved to the starting range
    np.testing.assert_allclose(real.tgt[:, 1] - real.tgt[0, 1], _period().tgt[:, 1], atol=1e-6)


def test_deterministic() -> None:
    cfg, R = _cfg()
    a = engage.engage(_period(), 5, 348, cfg, R)
    b = engage.engage(_period(), 5, 348, cfg, R)
    for u, v in zip(a, b, strict=True):
        assert np.array_equal(u.obs, v.obs) and np.array_equal(u.own, v.own)


def test_manoeuvre_tables_reach_the_bound() -> None:
    """The whole-period bound reads ``parameters.target_manoeuvres``; the development run had
    them elsewhere, so both bounds assumed a target at constant velocity."""
    cfg, R = _cfg()
    real, twin = engage.engage(_period(), 3, 348, cfg, R)
    for e in (real, twin):
        tab = e.meta["parameters"]["target_manoeuvres"]
        assert len(tab) == len(e.meta["manoeuvres"])
    row = real.meta["parameters"]["target_manoeuvres"][0]
    assert row["kind"] == "course" and abs(row["change"] - 1.0) < 0.05
    assert row["rate"] > 0.0
