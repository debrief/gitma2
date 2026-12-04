"""An ownship, bearings and an Annex B twin around a real target track (spec 049, task T009).

For a real 2-hour target period the ownship is the long simulator's (``long.sim._ownship``:
legs, a turn at each, steered on the true target, kept at 3 to 25 km), bearings are drawn at the
track's 5-s rows with σ and dropouts as Annex B. The **twin** is an Annex B target
(``long.sim._target_plan``/``_target``) from the real target's first state, with an ownship
drawn from a copy of the same stream: the same speed, turn rate, starting range and bearing,
leg lengths and bearing noise draws, steered on its own target. So a period and its twin
differ only in how the target moves (and, through steering, in the ownship's headings).
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from tma2.long.sim import TWO_PI, Engagement, H, _ownship, _target, _target_plan, _wrap
from tma2.real import segment
from tma2.real.track import TrackPeriod
from tma2.sim.geometry import turn_rows
from tma2.sim.prng import create_rng, derive_seed, gaussian, log_uniform, uniform, uniform01

TWIN_STREAM = np.uint64(0x0049_7A1E_5EED_0002)  # the twin's target plan: a stream of its own


def _fine(tgt: np.ndarray) -> tuple[Any, Any, Any, Any, int]:
    """A 5-s track on the long simulator's 0.5-s grid."""
    n = int(round(tgt[-1, 0] / H)) + 1
    tf = np.arange(n) * H
    x = np.interp(tf, tgt[:, 0], tgt[:, 1])
    y = np.interp(tf, tgt[:, 0], tgt[:, 2])
    c = np.mod(np.interp(tf, tgt[:, 0], np.unwrap(tgt[:, 3])), TWO_PI)
    v = np.interp(tf, tgt[:, 0], tgt[:, 4])
    return x, y, c, v, n


def _assemble(
    s: np.ndarray,
    osc: dict[str, Any],
    n: int,
    dt: float,
    v_own: float,
    turn_rate: float,
    tx: np.ndarray,
    ty: np.ndarray,
    tc: np.ndarray,
    tv: np.ndarray,
    sigma: float,
    dropout: float,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, list[list[int]]]:
    ox, oy, oc, ov, turns = _ownship(s, osc, n, dt, v_own, turn_rate, tx, ty)
    samples = int(round((n - 1) * H / dt)) + 1
    pick = np.round(np.arange(samples) * dt / H).astype(np.int64)
    t = np.arange(samples) * dt
    own = np.stack([t, ox[pick], oy[pick], oc[pick], ov[pick]], axis=1)
    tgt = np.stack([t, tx[pick], ty[pick], _wrap(tc[pick]), tv[pick]], axis=1)
    z = np.empty(samples)
    valid = np.empty(samples)
    for i in range(samples):
        g = gaussian(s)
        dropped = uniform01(s) < dropout
        b = math.atan2(tgt[i, 1] - own[i, 1], tgt[i, 2] - own[i, 2])
        z[i] = 0.0 if dropped else float(_wrap(b + sigma * g))
        valid[i] = 0.0 if dropped else 1.0
    obs = np.stack([t, z, valid], axis=1)
    own_turns = [
        [int(round(a / dt)), int(round(a / dt)) + turn_rows(b - a, dt)] for a, b in turns if b > a
    ]
    return own, tgt, obs, own_turns


def _meta(
    seed: int,
    index: int,
    dt: float,
    sigma: float,
    dropout: float,
    extra: dict[str, Any],
    table: list[dict[str, Any]],
) -> dict[str, Any]:
    """``table`` is the generator's ``target_manoeuvres`` form; it goes under ``parameters``,
    where the whole-period bound reads it (``timelate.bound``)."""
    return {
        "seed": str(int(derive_seed(np.uint64(seed), index))),
        "dataset_seed": seed,
        "index": index,
        "parameters": {
            "dt_s": dt,
            "noise_sigma_rad": sigma,
            "dropout_fraction": dropout,
            "target_manoeuvres": table,
        },
        **extra,
    }


def derived_table(derived: list[dict[str, Any]], dt: float) -> list[dict[str, Any]]:
    """Derived manoeuvres in the generator's table form, each at a constant rate over its span
    (an approximation for a real track: the bound on real periods is approximate too)."""
    out: list[dict[str, Any]] = []
    for m in derived:
        dur = max((m["end_index"] - m["start_index"]) * dt, dt)
        dc, dv = float(m["course_change_rad"]), float(m["speed_change_mps"])
        row: dict[str, Any] = {"kind": m["kind"], "start_time_s": float(m["start_time_s"])}
        if m["kind"] == "speed":
            row.update(change=dv, rate=abs(dv) / dur)
        else:
            row.update(change=dc, rate=abs(dc) / dur)
            if m["kind"] == "both":
                row.update(change2=dv, rate2=abs(dv) / dur)
        out.append(row)
    return out


def engage(
    period: TrackPeriod,
    index: int,
    seed: int,
    config: dict[str, Any],
    R: dict[str, Any],
    seg: segment.SegSettings | None = None,
) -> tuple[Engagement, Engagement]:
    """(real, twin) for one real period. ``config``: ``configs/real/engage.json`` (its
    ``ownship`` block is the long simulator's); ``R``: Annex B's ranges."""
    dt = float(config["dt_s"])
    sigma = float(config["noise_sigma_rad"])
    osc = config["ownship"]
    s = create_rng(np.uint64(derive_seed(np.uint64(seed), index)))
    v_own = uniform(s, R["ownship_speed_mps"]["min"], R["ownship_speed_mps"]["max"])
    turn_rate = uniform(s, R["ownship_turn_rate_rad_s"]["min"], R["ownship_turn_rate_rad_s"]["max"])
    rr = config["target_range0_m"]
    r0 = log_uniform(s, rr["min"], rr["max"])
    b0 = uniform(s, 0.0, TWO_PI)
    dropout = uniform(s, R["dropout_fraction"]["min"], R["dropout_fraction"]["max"])
    x0, y0 = r0 * math.sin(b0), r0 * math.cos(b0)
    s_twin = np.copy(s)  # the twin's ownship and noise: the same draws from here on

    # real target
    fx, fy, fc, fv, n = _fine(period.tgt)
    own, tgt, obs, own_turns = _assemble(
        s, osc, n, dt, v_own, turn_rate, fx + x0, fy + y0, fc, fv, sigma, dropout
    )
    derived = segment.derive(period.tgt, seg)
    rng_real = np.hypot(tgt[:, 1] - own[:, 1], tgt[:, 2] - own[:, 2])
    real_meta = _meta(
        seed,
        index,
        dt,
        sigma,
        dropout,
        {
            "kind": "real",
            "vessel_class": period.vclass,
            "track_resid_m": period.resid_m,
            "manoeuvres": [
                {"kind": m["kind"], "start_index": m["start_index"], "end_index": m["end_index"]}
                for m in derived
            ],
            "manoeuvres_source": "derived from the AIS track (tma2.real.segment)",
            "ownship_turns": own_turns,
            "target_range0_m": r0,
            "mean_range_m": float(rng_real.mean()),
            "min_range_m": float(rng_real.min()),
            "max_range_m": float(rng_real.max()),
        },
        derived_table(derived, dt),
    )
    real = Engagement(index, real_meta, own, tgt, obs)

    # twin: Annex B target from the real target's first state
    st = create_rng(np.uint64(derive_seed(np.uint64(seed) ^ TWIN_STREAM, index)))
    seconds = float(period.tgt[-1, 0])
    c0, v0 = float(period.tgt[0, 3]), float(period.tgt[0, 4])
    plan = _target_plan(st, R, seconds, dt, v0)
    tx, ty, tc, tv = _target(plan, n, x0, y0, c0, v0)
    own2, tgt2, obs2, own_turns2 = _assemble(
        s_twin, osc, n, dt, v_own, turn_rate, tx, ty, tc, tv, sigma, dropout
    )
    spans = []
    for m in plan:
        k = int(round(m["start_time_s"] / dt))
        dur = abs(m["change"]) / m["rate"]
        if m["kind"] == "both":
            dur = max(dur, abs(m["change2"]) / m["rate2"])
        spans.append({"kind": m["kind"], "start_index": k + 1, "end_index": k + turn_rows(dur, dt)})
    rng_twin = np.hypot(tgt2[:, 1] - own2[:, 1], tgt2[:, 2] - own2[:, 2])
    twin_meta = _meta(
        seed,
        index,
        dt,
        sigma,
        dropout,
        {
            "kind": "twin",
            "vessel_class": period.vclass,
            "manoeuvres": spans,
            "manoeuvres_source": "Annex B plan (the twin's truth)",
            "ownship_turns": own_turns2,
            "target_range0_m": r0,
            "mean_range_m": float(rng_twin.mean()),
            "min_range_m": float(rng_twin.min()),
            "max_range_m": float(rng_twin.max()),
        },
        plan,
    )
    twin = Engagement(index, twin_meta, own2, tgt2, obs2)
    return real, twin
