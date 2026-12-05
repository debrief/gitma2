"""The wander twin (spec 052, US2): spec 049's Annex B twin with real course and speed wander.

The twin is drawn exactly as ``engage.engage`` draws it: the same preamble on the period's
stream, the same Annex B plan from ``TWIN_STREAM``, and the same ownship and bearing noise from
a copy of the stream. Wander is added to the plan's course and speed profiles before positions
are integrated. It is a development quiet period's own course deviation c(t) − c(0) and speed
ratio v(t) / v(0), from the bank ``real/wander/bank.npy``. The row and a sign are drawn from a
stream of their own (``WANDER_STREAM``), so the Annex B twin and its draws are untouched.
``engage.py`` is not edited: a test checks that a zero row gives the Annex B twin exactly.

The truth table stays Annex B's plan. The bound and the references are told the manoeuvres and
not the wander, as on real tracks.
"""

from __future__ import annotations

import hashlib
import json
import math
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np

from tma2.long.sim import Engagement, H, _integrate, _profile, _target_plan
from tma2.real.engage import TWIN_STREAM, _assemble, _meta
from tma2.real.track import TrackPeriod
from tma2.sim.geometry import turn_rows
from tma2.sim.prng import create_rng, derive_seed, log_uniform, uniform, uniform01

WANDER_STREAM = np.uint64(0x0052_3A4D_E12B_0003)  # the wander twin's bank draws
BANK = Path("real/wander/bank.npy")
BANK_STEP_S = 30.0


def array_digest(a: np.ndarray) -> str:
    h = hashlib.sha256()
    h.update(str(a.dtype).encode() + str(a.shape).encode())
    h.update(np.ascontiguousarray(a).tobytes())
    return h.hexdigest()


@lru_cache(maxsize=2)
def load_bank(path: str = str(BANK)) -> tuple[np.ndarray, str]:
    """The bank and its array digest; the digest is checked against ``bank.json``."""
    bank = np.load(path)
    d = array_digest(bank)
    info = json.loads(Path(path).with_suffix(".json").read_text())
    if info["array_sha256"] != d:
        raise ValueError(f"wander bank digest {d} != bank.json {info['array_sha256']}")
    return bank, d


def draw(seed: int, index: int, rows: int) -> tuple[int, float]:
    """The bank row and course sign for period ``index``."""
    sw = create_rng(np.uint64(derive_seed(np.uint64(seed) ^ WANDER_STREAM, index)))
    j = min(int(uniform01(sw) * rows), rows - 1)
    sign = 1.0 if uniform01(sw) < 0.5 else -1.0
    return j, sign


def on_grid(series: np.ndarray, n: int) -> np.ndarray:
    """A bank series (30-s rows) on the long simulator's 0.5-s grid of ``n`` points, linear."""
    t = np.arange(n) * H
    tb = np.arange(series.shape[0]) * BANK_STEP_S
    out: np.ndarray = np.interp(t, tb, series.astype(np.float64))
    return out


def wander_twin(
    period: TrackPeriod,
    index: int,
    seed: int,
    config: dict[str, Any],
    R: dict[str, Any],
    bank: np.ndarray | None = None,
    row: tuple[np.ndarray, float] | None = None,
) -> Engagement:
    """The wander twin of ``engage.engage(period, index, seed, config, R)[1]``. ``row`` overrides
    the drawn (deviations [241, 2], sign) for tests."""
    dt = float(config["dt_s"])
    sigma = float(config["noise_sigma_rad"])
    osc = config["ownship"]
    s = create_rng(np.uint64(derive_seed(np.uint64(seed), index)))
    v_own = uniform(s, R["ownship_speed_mps"]["min"], R["ownship_speed_mps"]["max"])
    turn_rate = uniform(s, R["ownship_turn_rate_rad_s"]["min"], R["ownship_turn_rate_rad_s"]["max"])
    rr = config["target_range0_m"]
    r0 = log_uniform(s, rr["min"], rr["max"])
    b0 = uniform(s, 0.0, 2.0 * math.pi)
    dropout = uniform(s, R["dropout_fraction"]["min"], R["dropout_fraction"]["max"])
    x0, y0 = r0 * math.sin(b0), r0 * math.cos(b0)
    s_twin = np.copy(s)  # engage.engage's copy: the twin's ownship and noise draws

    n = int(round(period.tgt[-1, 0] / H)) + 1
    st = create_rng(np.uint64(derive_seed(np.uint64(seed) ^ TWIN_STREAM, index)))
    seconds = float(period.tgt[-1, 0])
    c0, v0 = float(period.tgt[0, 3]), float(period.tgt[0, 4])
    plan = _target_plan(st, R, seconds, dt, v0)
    ce, ve = [], []
    for m in plan:
        if m["kind"] == "course":
            ce.append((m["start_time_s"], m["change"], m["rate"]))
        elif m["kind"] == "speed":
            ve.append((m["start_time_s"], m["change"], m["rate"]))
        else:
            ce.append((m["start_time_s"], m["change"], m["rate"]))
            ve.append((m["start_time_s"], m["change2"], m["rate2"]))
    course = _profile(n, c0, ce)
    speed = _profile(n, v0, ve)

    if row is None:
        if bank is None:
            bank, digest = load_bank()
        else:
            digest = array_digest(bank)
        j, sign = draw(seed, index, bank.shape[0])
        dev = bank[j]
    else:
        dev, sign = row
        j, digest = -1, array_digest(dev)
    course = course + sign * on_grid(dev[:, 0], n)
    speed = speed * on_grid(dev[:, 1], n)
    tx, ty = _integrate(x0, y0, course, speed)

    own, tgt, obs, own_turns = _assemble(
        s_twin, osc, n, dt, v_own, turn_rate, tx, ty, course, speed, sigma, dropout
    )
    spans = []
    for m in plan:
        k = int(round(m["start_time_s"] / dt))
        dur = abs(m["change"]) / m["rate"]
        if m["kind"] == "both":
            dur = max(dur, abs(m["change2"]) / m["rate2"])
        spans.append({"kind": m["kind"], "start_index": k + 1, "end_index": k + turn_rows(dur, dt)})
    rng_w = np.hypot(tgt[:, 1] - own[:, 1], tgt[:, 2] - own[:, 2])
    meta = _meta(
        seed,
        index,
        dt,
        sigma,
        dropout,
        {
            "kind": "wander",
            "vessel_class": period.vclass,
            "manoeuvres": spans,
            "manoeuvres_source": "Annex B plan (the twin's truth; wander not in the table)",
            "ownship_turns": own_turns,
            "target_range0_m": r0,
            "mean_range_m": float(rng_w.mean()),
            "min_range_m": float(rng_w.min()),
            "max_range_m": float(rng_w.max()),
            "wander": {"bank_row": j, "sign": sign, "bank_sha256": digest},
        },
        plan,
    )
    return Engagement(index, meta, own, tgt, obs)
