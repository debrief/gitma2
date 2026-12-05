"""Spec 049 FR-003 / T007: how much of Annex B's manoeuvres survives AIS-like sampling.

Annex B targets (the long simulator's target model, configs/timelate/tl-ranges.json) are sampled
at the report times of real AIS (gaps drawn from the development split's committed reports, up
to the run rule's 180 s), with 10 m position noise, then rebuilt by tma2.real.track and
segmented by tma2.real.segment; the same targets sampled every 5 s are the control. Seeded from
spent seed 348 (spec 023's long-simulator seed, development use) through its own stream.
Development work: chooses the smoother weight and the segmentation thresholds.

Usage: uv run python scripts/research/real_fr003.py --out experiments/<id> [--count 200]
"""

from __future__ import annotations

import argparse
import glob
import itertools
import json
from pathlib import Path
from typing import Any

import numpy as np

from tma2.long.sim import H, _target, _target_plan
from tma2.real import segment, track
from tma2.real.ais import split_of
from tma2.sim.prng import create_rng, derive_seed, uniform

SEED = 348
STREAM = 0x0049_F003
LON0, LAT0 = -70.0, 40.0


def dev_gaps(sel: dict[str, Any], max_gap: float) -> np.ndarray:
    out = []
    for f in sorted(glob.glob("real/ais/2*.csv.gz")):
        day = Path(f).name[:10]
        if split_of(sel["salt"] + ":day", day, sel["split_shares"]) != "development":
            continue
        for r in track.read_day(f):
            g = np.diff(r.t)
            out.append(g[(g > 0) & (g <= max_gap)])
    return np.concatenate(out)


def truth(i: int, R: dict[str, Any], seconds: float) -> tuple[Any, ...]:
    s = create_rng(np.uint64(derive_seed(np.uint64(SEED ^ STREAM), i)))
    v0 = uniform(s, R["target_speed_mps"]["min"], R["target_speed_mps"]["max"])
    c0 = uniform(s, 0.0, 2 * np.pi)
    plan = _target_plan(s, R, seconds, 5.0, v0)
    n = int(round(seconds / H)) + 1
    x, y, c, v = _target(plan, n, 0.0, 0.0, c0, v0)
    return np.arange(n) * H, x, y, c, v, plan


def to_lonlat(x: np.ndarray, y: np.ndarray) -> tuple[Any, Any]:
    lat = LAT0 + np.degrees(y / track.EARTH_M)
    lon = LON0 + np.degrees(x / (track.EARTH_M * np.cos(np.radians(LAT0))))
    return lon, lat


def sample(tt: np.ndarray, gaps: np.ndarray | None, rng: np.random.Generator) -> np.ndarray:
    if gaps is None:
        return np.arange(0.0, tt[-1], 5.0)
    ts = [0.0]
    while ts[-1] < tt[-1]:
        ts.append(ts[-1] + float(rng.choice(gaps)))
    return np.asarray(ts[:-1])


def true_spans(
    plan: list[dict[str, Any]], start: float, length: float
) -> list[tuple[float, float]]:
    out = []
    for m in plan:
        if m["kind"] == "course":
            dur = abs(m["change"]) / m["rate"]
        elif m["kind"] == "speed":
            dur = abs(m["change"]) / m["rate"]
        else:
            dur = max(abs(m["change"]) / m["rate"], abs(m["change2"]) / m["rate2"])
        a, b = m["start_time_s"] - start, m["start_time_s"] + dur - start
        if b >= 0 and a <= length:
            out.append((a, b))
    return out


def score(
    tsp: list[tuple[float, float]], dsp: list[dict[str, Any]], dt: float, tol: float
) -> dict[str, Any]:
    """A true manoeuvre is found when a derived one starts within ``tol`` of its start (each
    derived manoeuvre matches at most one); unmatched derived ones are false."""
    d = sorted(m["start_index"] * dt for m in dsp)
    used = [False] * len(d)
    found, timing = 0, []
    for a, _b in sorted(tsp):
        best = None
        for j, x in enumerate(d):
            if (
                not used[j]
                and abs(x - a) <= tol
                and (best is None or abs(x - a) < abs(d[best] - a))
            ):
                best = j
        if best is not None:
            used[best] = True
            found += 1
            timing.append(d[best] - a)
    false = used.count(False)
    return {"true": len(tsp), "found": found, "false": false, "timing": timing}


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    p.add_argument("--count", type=int, default=200)
    a = p.parse_args()
    R = json.loads(Path("configs/timelate/tl-ranges.json").read_text())
    sel = json.loads(Path("configs/real/selection.json").read_text())
    st0 = track.Settings()
    gaps = dev_gaps(sel, st0.max_gap_s)
    seconds = st0.period_s + 2 * st0.margin_s + 600.0
    lams = [1e3, 1e4, 1e5, 1e6]
    segs = {
        f"r{r}-a{acc}": segment.SegSettings(rate_rad_s=np.radians(r), acc_mps2=acc)
        for r, acc in itertools.product([0.1, 0.15, 0.25, 0.4], [0.006, 0.01, 0.02])
    }
    res: dict[str, dict[str, Any]] = {}
    track_err: dict[str, list[float]] = {}
    for i in range(a.count):
        tt, x, y, c, v, plan = truth(i, R, seconds)
        for mode in ("ais", "5s"):
            rng = np.random.default_rng([SEED, STREAM, i, 0 if mode == "ais" else 1])
            ts = sample(tt, gaps if mode == "ais" else None, rng)
            sx = np.interp(ts, tt, x) + rng.normal(0.0, 10.0, len(ts))
            sy = np.interp(ts, tt, y) + rng.normal(0.0, 10.0, len(ts))
            lon, lat = to_lonlat(sx, sy)
            sog = np.interp(ts, tt, v) / track.KNOT
            rep = track.Reports(f"sim/{i}", "sim", ts, lon, lat, np.maximum(sog, 3.0))
            for lam in lams:
                st = track.Settings(lam=lam)
                ps, _ = track.periods(rep, st)
                if not ps:
                    continue
                pp = ps[0]
                # truth on the period's rows, in the period's frame (origin at the fit's start)
                tr = pp.t0 + pp.tgt[:, 0]
                ex = np.interp(tr, tt, x) - np.interp(tr[0], tt, x)
                ey = np.interp(tr, tt, y) - np.interp(tr[0], tt, y)
                pos = np.hypot(pp.tgt[:, 1] - ex, pp.tgt[:, 2] - ey)
                cerr = np.abs(segment._wrap(pp.tgt[:, 3] - np.interp(tr, tt, c)))
                track_err.setdefault(f"{mode}-lam{lam:g}-pos_m", []).append(float(np.median(pos)))
                track_err.setdefault(f"{mode}-lam{lam:g}-course_deg", []).append(
                    float(np.degrees(np.median(cerr)))
                )
                tsp = true_spans(plan, pp.t0, st.period_s)
                for name, ss in segs.items():
                    sc = score(tsp, segment.derive(pp.tgt, ss), st.dt_s, 120.0)
                    k = f"{mode}|lam{lam:g}|{name}"
                    r = res.setdefault(
                        k, {"true": 0, "found": 0, "false": 0, "periods": 0, "t": []}
                    )
                    r["true"] += sc["true"]
                    r["found"] += sc["found"]
                    r["false"] += sc["false"]
                    r["periods"] += 1
                    r["t"] += sc["timing"]
    rows = []
    for k, r in sorted(res.items()):
        mode, lam, seg = k.split("|")
        rows.append(
            {
                "mode": mode,
                "lam": lam,
                "seg": seg,
                "periods": r["periods"],
                "true": r["true"],
                "found_share": r["found"] / max(r["true"], 1),
                "false_per_period": r["false"] / max(r["periods"], 1),
                "timing_median_s": float(np.median(r["t"])) if r["t"] else None,
                "timing_abs_p90_s": float(np.percentile(np.abs(r["t"]), 90)) if r["t"] else None,
            }
        )
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    summary = {
        "count": a.count,
        "gap_quantiles_s": {q: float(np.percentile(gaps, q)) for q in (10, 50, 90, 99)},
        "track_error_median": {k: float(np.median(v)) for k, v in track_err.items()},
        "rows": rows,
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    for r in rows:
        print(r)
    print(json.dumps(summary["track_error_median"], indent=1))


if __name__ == "__main__":
    main()
