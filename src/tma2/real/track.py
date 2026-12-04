"""Target tracks from AIS reports (spec 049, task T006).

Reports of one vessel on one day become 2-hour periods on a 5-second grid in a local flat-earth
frame (x east, y north, metres; time from the period's start). Positions are smoothed by a
penalised least-squares fit on the grid (a Whittaker smoother with third differences: a cubic
smoothing spline in discrete form), observed by linear interpolation at each report's time;
course and speed come from the fitted positions. NumPy only.
"""

from __future__ import annotations

import csv
import datetime as dt
import gzip
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

EARTH_M = 6_371_008.8
KNOT = 0.514444


@dataclass
class Reports:
    """One vessel's reports on one day, sorted by time (seconds from the day's start)."""

    key: str  # "<day>/<mmsi>"; never shown in a result
    vclass: str
    t: np.ndarray
    lon: np.ndarray
    lat: np.ndarray
    sog: np.ndarray  # knots


@dataclass
class Settings:
    dt_s: float = 5.0
    period_s: float = 7200.0
    margin_s: float = 600.0  # data either side used by the smoother when available
    max_gap_s: float = 180.0
    min_sog_kn: float = 3.0
    max_implied_kn: float = 40.0
    lam: float = 1.0e5  # smoothing weight on third differences (chosen by FR-003, T007)
    noise_m: float = 10.0  # assumed position sd, sets the data weight


@dataclass
class TrackPeriod:
    key: str
    vclass: str
    t0: float  # period start, seconds from the day's start (kept for provenance only)
    tgt: np.ndarray  # [S, 5]: t, x, y, course, speed (course clockwise from north, rad)
    fixes: np.ndarray  # [F, 3]: t, x, y of the reports inside the period
    resid_m: float  # RMS of fitted minus reported positions inside the period
    meta: dict[str, Any] = field(default_factory=dict)


CLASSES = {"cargo": (70, 79), "tanker": (80, 89), "passenger": (60, 69), "fishing": (30, 30)}


def _class(vtype: str) -> str:
    try:
        v = int(float(vtype))
    except ValueError:
        return "other"
    for name, (lo, hi) in CLASSES.items():
        if lo <= v <= hi:
            return name
    return "other"


def read_day(path: str | Path) -> list[Reports]:
    """Every vessel in one committed day file."""
    day = Path(path).name[:10]
    t0 = dt.datetime.fromisoformat(day)
    rows: dict[str, list[tuple[float, float, float, float]]] = defaultdict(list)
    vtype: dict[str, str] = {}
    with gzip.open(path, "rt", newline="") as f:
        for r in csv.DictReader(f):
            m = r["mmsi"]
            try:
                t = (dt.datetime.fromisoformat(r["base_date_time"]) - t0).total_seconds()
                rows[m].append((t, float(r["longitude"]), float(r["latitude"]), float(r["sog"])))
            except ValueError:
                continue
            if r.get("vessel_type"):
                vtype[m] = r["vessel_type"]
    out = []
    for m in sorted(rows):
        a = np.array(sorted(rows[m]), dtype=np.float64)
        out.append(
            Reports(f"{day}/{m}", _class(vtype.get(m, "")), a[:, 0], a[:, 1], a[:, 2], a[:, 3])
        )
    return out


def to_local(lon: np.ndarray, lat: np.ndarray, lon0: float, lat0: float) -> tuple[Any, Any]:
    """Equirectangular projection about (lon0, lat0), metres."""
    x = np.radians(lon - lon0) * EARTH_M * np.cos(np.radians(lat0))
    y = np.radians(lat - lat0) * EARTH_M
    return x, y


def clean(t: np.ndarray, x: np.ndarray, y: np.ndarray, max_kn: float) -> np.ndarray:
    """Indices kept: unique times, and no fix implying more than ``max_kn`` from the last kept."""
    keep = [0] if len(t) else []
    for i in range(1, len(t)):
        j = keep[-1]
        d = t[i] - t[j]
        if d <= 0.0:
            continue
        if np.hypot(x[i] - x[j], y[i] - y[j]) / d > max_kn * KNOT:
            continue
        keep.append(i)
    return np.asarray(keep, dtype=np.int64)


def smooth(
    tf: np.ndarray, zf: np.ndarray, grid: np.ndarray, lam: float, noise_m: float
) -> np.ndarray:
    """Whittaker smoother: minimise Σ (A z − zf)²/noise² + lam/noise² Σ (Δ³z)² on ``grid``,
    with A the linear interpolation of the grid at the report times."""
    n = len(grid)
    h = grid[1] - grid[0]
    u = (tf - grid[0]) / h
    i0 = np.clip(np.floor(u).astype(np.int64), 0, n - 2)
    w = u - i0
    ata = np.zeros((n, n))
    atz = np.zeros(n)
    for k in range(len(tf)):
        a, b, wa, wb = i0[k], i0[k] + 1, 1.0 - w[k], w[k]
        ata[a, a] += wa * wa
        ata[a, b] += wa * wb
        ata[b, a] += wa * wb
        ata[b, b] += wb * wb
        atz[a] += wa * zf[k]
        atz[b] += wb * zf[k]
    d = np.diff(np.eye(n), n=3, axis=0)
    z: np.ndarray = np.linalg.solve(ata + lam * (d.T @ d), atz)
    return z


def course_speed(x: np.ndarray, y: np.ndarray, h: float) -> tuple[Any, Any]:
    vx, vy = np.gradient(x, h), np.gradient(y, h)
    return np.mod(np.arctan2(vx, vy), 2 * np.pi), np.hypot(vx, vy)


def runs(t: np.ndarray, sog: np.ndarray, s: Settings) -> list[tuple[int, int]]:
    """Maximal index runs with gaps ≤ max_gap_s and every report's sog ≥ min_sog_kn."""
    out = []
    a = None
    for i in range(len(t)):
        ok = sog[i] >= s.min_sog_kn
        cont = a is not None and t[i] - t[i - 1] <= s.max_gap_s
        if ok and cont:
            continue
        if a is not None and i - 1 > a:
            out.append((a, i - 1))
        a = i if ok else None
    if a is not None and len(t) - 1 > a:
        out.append((a, len(t) - 1))
    return out


def starts(r: Reports, s: Settings | None = None) -> list[float]:
    """The start times of ``periods(r, s)``, without fitting (cheap; for ordinals)."""
    s = s or Settings()
    if len(r.t) < 2:
        return []
    x, y = to_local(r.lon, r.lat, float(r.lon[0]), float(r.lat[0]))
    k = clean(r.t, x, y, s.max_implied_kn)
    t, sog = r.t[k], r.sog[k]
    out = []
    for a, b in runs(t, sog, s):
        start = t[a]
        while start + s.period_s <= t[b]:
            out.append(float(start))
            start += s.period_s
    return out


def periods(
    r: Reports, s: Settings | None = None, only: set[float] | None = None
) -> tuple[list[TrackPeriod], dict[str, int]]:
    """Non-overlapping 2-hour periods of one vessel's day, and counts of what was dropped.
    ``only``: build just the periods starting at these times (from ``starts``)."""
    s = s or Settings()
    counts = {"fixes": len(r.t), "rejected_fixes": 0, "runs": 0, "periods": 0}
    if len(r.t) < 2:
        return [], counts
    x, y = to_local(r.lon, r.lat, float(r.lon[0]), float(r.lat[0]))
    k = clean(r.t, x, y, s.max_implied_kn)
    counts["rejected_fixes"] = len(r.t) - len(k)
    t, x, y, sog = r.t[k], x[k], y[k], r.sog[k]
    out: list[TrackPeriod] = []
    for a, b in runs(t, sog, s):
        counts["runs"] += 1
        start = t[a]
        while start + s.period_s <= t[b]:
            if only is not None and float(start) not in only:
                start += s.period_s
                continue
            lo = max(t[a], start - s.margin_s)
            hi = min(t[b], start + s.period_s + s.margin_s)
            grid = np.arange(lo, hi + 1e-9, s.dt_s)
            sel = (t >= lo) & (t <= hi)
            zx = smooth(t[sel], x[sel], grid, s.lam, s.noise_m)
            zy = smooth(t[sel], y[sel], grid, s.lam, s.noise_m)
            c, v = course_speed(zx, zy, s.dt_s)
            i0 = int(round((start - lo) / s.dt_s))
            m = int(round(s.period_s / s.dt_s)) + 1
            sl = slice(i0, i0 + m)
            ox, oy = zx[sl][0], zy[sl][0]
            tgt = np.stack([np.arange(m) * s.dt_s, zx[sl] - ox, zy[sl] - oy, c[sl], v[sl]], axis=1)
            inside = (t >= start) & (t <= start + s.period_s)
            fx = np.stack([t[inside] - start, x[inside] - ox, y[inside] - oy], axis=1)
            gx = np.interp(fx[:, 0], tgt[:, 0], tgt[:, 1])
            gy = np.interp(fx[:, 0], tgt[:, 0], tgt[:, 2])
            resid = float(np.sqrt(np.mean((gx - fx[:, 1]) ** 2 + (gy - fx[:, 2]) ** 2)))
            out.append(TrackPeriod(r.key, r.vclass, float(start), tgt, fx, resid))
            counts["periods"] += 1
            start += s.period_s
    return out, counts
