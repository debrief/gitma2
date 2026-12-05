"""Spec 049 T006/T008: the AIS track builder and the derived manoeuvre table."""

from __future__ import annotations

import numpy as np

from tma2.real import segment, track


def _reports(t: np.ndarray, x: np.ndarray, y: np.ndarray, sog_kn: float = 10.0) -> track.Reports:
    lat0, lon0 = 40.0, -70.0
    lat = lat0 + np.degrees(y / track.EARTH_M)
    lon = lon0 + np.degrees(x / (track.EARTH_M * np.cos(np.radians(lat0))))
    return track.Reports("d/1", "cargo", t, lon, lat, np.full(len(t), sog_kn))


def test_straight_track_reproduced() -> None:
    t = np.arange(0.0, 8000.0, 60.0)
    v = 5.0
    r = _reports(t, v * t * np.sin(1.0), v * t * np.cos(1.0))
    ps, counts = track.periods(r)
    assert counts["periods"] == 1 and len(ps) == 1
    p = ps[0]
    assert p.tgt.shape == (1441, 5)
    assert p.resid_m < 1.0
    np.testing.assert_allclose(p.tgt[:, 4], v, atol=0.01)
    np.testing.assert_allclose(p.tgt[:, 3], 1.0, atol=1e-3)
    assert segment.derive(p.tgt) == []


def test_gap_splits_runs_and_slow_rows_end_them() -> None:
    t = np.concatenate([np.arange(0.0, 8000.0, 60.0), np.arange(8400.0, 9000.0, 60.0)])
    r = _reports(t, 5.0 * t, 0.0 * t)
    assert len(track.runs(r.t, r.sog, track.Settings())) == 2
    slow = r.sog.copy()
    slow[50] = 1.0
    assert len(track.runs(r.t, slow, track.Settings())) == 3


def test_implied_speed_rejects_a_jump() -> None:
    t = np.arange(0.0, 600.0, 60.0)
    x = 5.0 * t
    x[4] += 5000.0
    keep = track.clean(t, x, 0.0 * t, 40.0)
    assert 4 not in keep and len(keep) == len(t) - 1


def test_turn_is_derived_with_its_time() -> None:
    h = 5.0
    t = np.arange(0.0, 7205.0, h)
    c = np.where(t < 3000.0, 0.0, np.minimum((t - 3000.0) * np.radians(0.5), np.radians(60.0)))
    v = np.full(len(t), 5.0)
    x = np.concatenate([[0.0], np.cumsum(v[1:] * np.sin(c[1:]) * h)])
    y = np.concatenate([[0.0], np.cumsum(v[1:] * np.cos(c[1:]) * h)])
    tgt = np.stack([t, x, y, c, v], axis=1)
    m = segment.derive(tgt)
    assert len(m) == 1 and m[0]["kind"] == "course"
    assert abs(m[0]["start_time_s"] - 3000.0) <= 30.0
    assert abs(np.degrees(m[0]["course_change_rad"]) - 60.0) < 5.0
