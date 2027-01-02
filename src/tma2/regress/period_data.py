"""The on-the-fly stream of periods (spec 016 research R9): engagements from a seed, each cut to
a period as Gate T cuts them, never stored.

Update ``u`` of a configuration reads engagement indices ``stream_indices(cfg, u)`` of the
stream seed. Each engagement draws its family (Annex B, randomised statistics, quiet) and its
bearing-error overlay (none, correlated, outliers, both) from its own sub-stream, seeded from
the engagement's seed, so the generator's draws are untouched and a batch is a pure function of
(configuration, mix, update). Every draw is made for every engagement in one fixed order,
whichever family or overlay it selects. Ranges are per engagement (no grouping): the kernel
reads one flat ranges row per engagement. The overlay is spec 010's
(``sim.mismatch.apply_mismatch``, seeded as ``sim.generate.run_kernel`` seeds it); bias and the
sigma factor are never set.

Per 5-second row of a period: spec 012's canonical-frame features (rotated to the period's
first valid bearing; ownship motion as displacements, so the period's start is the origin), the
time from the period's start ÷ 7,200 s and the period's length ÷ 7,200 s. Targets: spec 012's
(ln(range ÷ 10 km), velocity ÷ 10 m/s in the frame) and whether a target manoeuvre is in
progress at the row (``Period.spans``: rows start_index … end_index).
"""

from __future__ import annotations

import json
import math
import os
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

import numpy as np
from numba import njit, prange, uint64

from tma2.sim import mismatch as mm
from tma2.sim import ranges as rg
from tma2.sim import scenario as sc
from tma2.sim.geometry import bearing_of, f32_angle
from tma2.sim.prng import create_rng, derive_seed, mix64, uniform01, uniform_int

from .data import stream_indices
from .frame import N_FEATURES, features, targets
from .model import RegressorConfig

if TYPE_CHECKING:
    from tma2.timelate.periods import Period

# As ``tma2.timelate.periods`` (CUT_STREAM, MIN_SECONDS). That module is not imported here: it
# pulls in the scorers and their dependencies, which the GPU image does not carry. ``_cuts``
# repeats its ``cut``; tests/unit/test_period_model.py holds the two equal.
CUT_STREAM = np.uint64(0x7D3A_91C4_55E0_13B7)
MIN_SECONDS = 1200.0
MIX_STREAM = np.uint64(0x5C1E_A07B_93D2_46F1)  # distinguishes the mix's sub-stream
T_UNIT = 7200.0  # s
N_PERIOD_FEATURES = N_FEATURES + 2
FAMILIES = ("annex_b", "randomised", "quiet")
# Overnight AIS model (2026-12-08): engagements around real target tracks (``sources`` in a mix
# file), family codes after the generator's three. ``FAMILIES`` stays the generator's (mix
# files name those only); ``ALL_FAMILIES`` labels every code.
SOURCES = ("ais", "wander")
ALL_FAMILIES = FAMILIES + SOURCES
SOURCE_STREAM = np.uint64(0x0A15_2026_1208_0001)  # source and track draws
OVERLAYS = ("none", "correlated", "outliers", "both")
# Leg-splitter fine-tune (2026-12-23): more ownship turns and bearings lost around every ownship
# turn (``ownship`` in a mix file), from a sub-stream of their own.
OWNSHIP_STREAM = np.uint64(0x5B11_77E2_2026_1223)
MOST_EXTRA_TURNS = 8
# columns of an engagement's ownship plan: the loss tail (s; NaN: nothing lost), the turn rate of
# the extra turns, then (leg before it in s, signed angle) of each extra turn (NaN: none)
O_TAIL, O_RATE, O_TURNS = 0, 1, 2
O_LEN = O_TURNS + 2 * MOST_EXTRA_TURNS

# Long gaps in contact (2027-01-02, ``gaps`` in a mix file): a period becomes two or three
# observed periods with the bearings between them lost, from a sub-stream of their own.
GAP_STREAM = np.uint64(0x6A95_2027_0102_0001)

# The sub-stream's draws, in order.
U_FAMILY, U_LEG, U_ANGLE, U_RATE, U_DV, U_ACC, U_COURSE, U_SPEED = range(8)
U_OVERLAY, U_KIND, U_TAU, U_SHARE, U_OUT_RATE, U_OUT_SPREAD = range(8, 14)
# spec 051: optional extra overlays (``overlay.extra``), drawn after the first fourteen so that a
# mix without them, and the first fourteen draws of any mix, are what they always were
U_X_SIGMA, U_X_SIGMA_K, U_X_BIAS, U_X_BIAS_SD, U_X_BIAS_TAU = range(14, 19)
N_DRAWS = 19


@dataclass
class PeriodTensors:
    f: np.ndarray  # [B, R, 9] float32
    y: np.ndarray  # [B, R, 3] float32
    mask: np.ndarray  # [B, R] rows of the period
    man: np.ndarray  # [B, R] a target manoeuvre is in progress
    index: np.ndarray  # [B] engagement index in the stream
    first: np.ndarray  # [B] the period's first row in its engagement
    rows: np.ndarray  # [B]
    family: np.ndarray  # [B] index into FAMILIES
    overlay: np.ndarray  # [B] index into OVERLAYS
    condition: np.ndarray  # [B, M_LEN] the overlay's parameters (NaN: kind off)


FIELDS = ("f", "y", "mask", "man", "index", "first", "rows", "family", "overlay", "condition")


@dataclass(frozen=True)
class Mix:
    """A mix file with its ranges loaded and flattened."""

    raw: dict[str, Any]
    base: dict[str, Any]
    R_base: np.ndarray
    R_quiet: np.ndarray
    rmax: int
    dt: float


def _resolve(path: str, mix_path: Path) -> Path:
    """A path named in a mix file: as given, else from the repository the mix file is in."""
    p = Path(path)
    return p if p.exists() else mix_path.resolve().parents[2] / path


def load_mix(path: str) -> Mix:
    raw: dict[str, Any] = json.loads(Path(path).read_text())
    base = json.loads(_resolve(raw["base_ranges"], Path(path)).read_text())
    quiet = json.loads(_resolve(raw["quiet_ranges"], Path(path)).read_text())
    if rg.rows_for(base) != rg.rows_for(quiet) or base["dt_s"] != quiet["dt_s"]:
        raise ValueError("the mix's ranges must share rows and dt")
    fam = raw["families"]
    if set(fam) != set(FAMILIES) or abs(sum(fam.values()) - 1.0) > 1e-9:
        raise ValueError("families must be annex_b, randomised and quiet, summing to 1")
    kinds = raw["overlay"]["kinds"]
    if set(kinds) != set(OVERLAYS[1:]) or abs(sum(kinds.values()) - 1.0) > 1e-9:
        raise ValueError("overlay kinds must be correlated, outliers and both, summing to 1")
    if raw["overlay"]["corr_share"]["max"] >= 1.0 or raw["overlay"]["outlier_rate"]["max"] >= 1.0:
        raise ValueError("corr_share and outlier_rate must stay below 1")
    extra = raw["overlay"].get("extra") or {}
    if set(extra) - {"sigma_factor", "bias"}:
        raise ValueError("overlay.extra knows sigma_factor and bias only")
    if "sigma_factor" in extra and float(extra["sigma_factor"]["k_max"]["min"]) < 1.0:
        raise ValueError("overlay.extra.sigma_factor.k_max must be at least 1")
    b = extra.get("bias")
    if b and not (float(b["bias_sd_rad"]["min"]) > 0 and float(b["bias_tau_s"]["min"]) > 0):
        raise ValueError("overlay.extra.bias: bias_sd_rad and bias_tau_s must be positive")
    o = raw.get("ownship")
    if o is not None:
        if set(o) != {"extra_turns", "bearing_loss"}:
            raise ValueError("ownship: extra_turns and bearing_loss")
        x, y = o["extra_turns"], o["bearing_loss"]
        if min(x["leg_s"]["min"], x["angle_abs_rad"]["min"], x["rate_rad_s"]["min"]) <= 0:
            raise ValueError("ownship.extra_turns: legs, angles and rates must be positive")
        if float(y["tail_s"]["min"]) < 0:
            raise ValueError("ownship.bearing_loss: tail_s must not be negative")
        if raw.get("sources") is not None and float(x["fraction"]) != 0.0:
            raise ValueError("ownship.extra_turns changes generated engagements only: with "
                             "sources its fraction must be 0")  # fmt: skip
    g = raw.get("gaps")
    if g is not None:
        if set(g) != {"fraction", "two_gaps", "gap_s", "period_min_s"}:
            raise ValueError("gaps: fraction, two_gaps, gap_s and period_min_s")
        if not 0 < float(g["gap_s"]["min"]) <= float(g["gap_s"]["max"]):
            raise ValueError("gaps.gap_s: 0 < min <= max")
        if float(g["period_min_s"]) <= 0:
            raise ValueError("gaps.period_min_s must be positive")
    src = raw.get("sources")
    if src is not None:
        if set(src) != {"ais", "wander", "bank", "bank_sha256", "engage", "ais_ranges",
                        "wander_ranges", "wander_bank"}:  # fmt: skip
            raise ValueError("sources: ais, wander, bank, bank_sha256, engage, ais_ranges, "
                             "wander_ranges and wander_bank")  # fmt: skip
        if float(src["ais"]) < 0 or float(src["wander"]) < 0 or src["ais"] + src["wander"] > 1:
            raise ValueError("sources: ais and wander are shares summing to at most 1")
    mix = Mix(
        raw,
        base,
        rg.flatten_ranges(base),
        rg.flatten_ranges(quiet),
        rg.rows_for(base),
        base["dt_s"],
    )
    for u in (0.0, 1.0):  # the family's corners must be ranges the generator accepts
        rg.validate_ranges(randomised_ranges(mix, np.full(N_DRAWS, u)))
    return mix


def _between(lim: dict[str, float], u: float) -> float:
    return float(lim["min"]) + (float(lim["max"]) - float(lim["min"])) * u


def randomised_ranges(mix: Mix, u: np.ndarray) -> dict[str, Any]:
    """The randomised-statistics family's ranges for one engagement's draws ``u``: the base
    ranges with their own leg mean (sd a fixed share of it), the turn-angle range and the
    maxima of turn rate, speed change and acceleration each scaled by its own factor, and
    perturbed kind weights."""
    p, base = mix.raw["randomised"], mix.base
    mean = _between(p["leg_mean_s"], float(u[U_LEG]))

    def scaled(key: str, draw: int, both: bool = False, cap: float = math.inf) -> dict[str, float]:
        """The base range with its maximum (``both``: and its minimum) times the factor."""
        k = _between(p["scale"], float(u[draw]))
        lo = float(base[key]["min"]) * (k if both else 1.0)
        return {"min": lo, "max": max(min(float(base[key]["max"]) * k, cap), lo)}

    course = _between(p["course_weight"], float(u[U_COURSE]))
    speed = (1.0 - course) * _between(p["speed_share_of_rest"], float(u[U_SPEED]))
    return {
        **base,
        "target_leg_length_s": {
            "mean": mean,
            "sd": float(p["leg_sd_over_mean"]) * mean,
            "min": float(p["leg_min_s"]),
        },
        "target_manoeuvre_angle_abs_rad": scaled(
            "target_manoeuvre_angle_abs_rad", U_ANGLE, True, math.pi
        ),
        "target_turn_rate_rad_s": scaled("target_turn_rate_rad_s", U_RATE),
        "target_speed_change_abs_mps": scaled("target_speed_change_abs_mps", U_DV),
        "target_speed_change_rate_mps2": scaled("target_speed_change_rate_mps2", U_ACC),
        "target_change_kind_weights": {
            "course": course,
            "speed": speed,
            "both": 1.0 - course - speed,
        },
    }


@njit(cache=True)
def _draws(stream_seed: uint64, indices: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """([B] engagement seeds, [B, N_DRAWS] uniforms of each engagement's mix sub-stream)."""
    n = indices.shape[0]
    seeds = np.empty(n, dtype=np.uint64)
    u = np.empty((n, N_DRAWS))
    for b in range(n):
        seeds[b] = derive_seed(stream_seed, indices[b])
        s = create_rng(mix64(seeds[b] ^ MIX_STREAM))
        for j in range(N_DRAWS):
            u[b, j] = uniform01(s)
    return seeds, u


@njit(cache=True)
def _cuts(seeds: np.ndarray, samples: np.ndarray, lo: int) -> tuple[np.ndarray, np.ndarray]:
    """(first row [B], rows [B]) of each engagement's period: ``timelate.periods.cut``."""
    n = seeds.shape[0]
    first = np.zeros(n, dtype=np.int64)
    rows = np.empty(n, dtype=np.int64)
    for b in range(n):
        if samples[b] <= lo:
            rows[b] = samples[b]
            continue
        s = create_rng(mix64(seeds[b] ^ CUT_STREAM))
        rows[b] = lo + uniform_int(s, samples[b] - lo + 1)
        first[b] = uniform_int(s, samples[b] - rows[b] + 1)
    return first, rows


def assign(mix: Mix, u: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """From the draws [B, N_DRAWS]: (family [B], overlay [B], ranges rows [B, R_LEN], overlay
    conditions [B, M_LEN])."""
    n = u.shape[0]
    fam = mix.raw["families"]
    family = np.where(
        u[:, U_FAMILY] < fam["annex_b"],
        0,
        np.where(u[:, U_FAMILY] < fam["annex_b"] + fam["randomised"], 1, 2),
    ).astype(np.int8)
    R = np.where((family == 2)[:, None], mix.R_quiet[None, :], mix.R_base[None, :])
    for b in np.flatnonzero(family == 1):
        R[b] = rg.flatten_ranges(randomised_ranges(mix, u[b]))
    ov = mix.raw["overlay"]
    k = u[:, U_KIND]
    kind = np.where(
        k < ov["kinds"]["correlated"],
        1,
        np.where(k < ov["kinds"]["correlated"] + ov["kinds"]["outliers"], 2, 3),
    )
    overlay = np.where(u[:, U_OVERLAY] < ov["fraction"], kind, 0).astype(np.int8)
    M = np.full((n, mm.M_LEN), np.nan)
    corr = (overlay == 1) | (overlay == 3)
    out = (overlay == 2) | (overlay == 3)
    for col, key, draw, on in (
        (mm.M_CORR_TAU, "corr_tau_s", U_TAU, corr),
        (mm.M_CORR_SHARE, "corr_share", U_SHARE, corr),
        (mm.M_OUT_RATE, "outlier_rate", U_OUT_RATE, out),
        (mm.M_OUT_SPREAD, "outlier_spread", U_OUT_SPREAD, out),
    ):
        lo, hi = float(ov[key]["min"]), float(ov[key]["max"])
        M[on, col] = lo + (hi - lo) * u[on, draw]
    extra = ov.get("extra") or {}
    if "sigma_factor" in extra:  # an untold bearing sd, independent of the overlay's kind
        x = extra["sigma_factor"]
        on = u[:, U_X_SIGMA] < float(x["fraction"])
        lo, hi = float(x["k_max"]["min"]), float(x["k_max"]["max"])
        M[on, mm.M_SIGMA_K] = lo + (hi - lo) * u[on, U_X_SIGMA_K]
    if "bias" in extra:  # a slow bias
        x = extra["bias"]
        on = u[:, U_X_BIAS] < float(x["fraction"])
        for col, key, draw in (
            (mm.M_BIAS_SD, "bias_sd_rad", U_X_BIAS_SD),
            (mm.M_BIAS_TAU, "bias_tau_s", U_X_BIAS_TAU),
        ):
            lo, hi = float(x[key]["min"]), float(x[key]["max"])
            M[on, col] = lo + (hi - lo) * u[on, draw]
    return family, overlay, R, M


def ownship_plan(mix: Mix, seeds: np.ndarray) -> np.ndarray:
    """[B, O_LEN] what a mix's ``ownship`` block does to each engagement; all NaN without one.
    Every draw is made whichever options an engagement gets."""
    n = seeds.shape[0]
    plan = np.full((n, O_LEN), np.nan)
    o = mix.raw.get("ownship")
    if o is None:
        return plan
    x, y = o["extra_turns"], o["bearing_loss"]
    for b in range(n):
        s = create_rng(np.uint64(mix64(np.uint64(seeds[b]) ^ OWNSHIP_STREAM)))
        u = [uniform01(s) for _ in range(4 + 3 * MOST_EXTRA_TURNS)]
        if u[0] < float(y["fraction"]):
            plan[b, O_TAIL] = _between(y["tail_s"], u[1])
        if u[2] < float(x["fraction"]):
            plan[b, O_RATE] = _between(x["rate_rad_s"], u[3])
            for j in range(MOST_EXTRA_TURNS):
                leg, angle, side = u[4 + 3 * j : 7 + 3 * j]
                plan[b, O_TURNS + 2 * j] = _between(x["leg_s"], leg)
                a = _between(x["angle_abs_rad"], angle)
                plan[b, O_TURNS + 2 * j + 1] = a if side < 0.5 else -a
    return plan


def gap_rows(mix: Mix, seeds: np.ndarray, rows: np.ndarray) -> list[list[tuple[int, int]]]:
    """Per period, the (first, end) rows of its long gaps (``gaps`` in the mix; none without).
    A share ``fraction`` of periods gets one gap, or two with probability ``two_gaps``, each
    ``gap_s`` long, wherever every observed period keeps ``period_min_s``; a period too short
    for two gaps gets one, too short for one gets none. Every draw is made whatever is used."""
    out: list[list[tuple[int, int]]] = [[] for _ in range(seeds.shape[0])]
    g = mix.raw.get("gaps")
    if g is None:
        return out
    lo, hi = (int(round(float(g["gap_s"][k]) / mix.dt)) for k in ("min", "max"))
    keep = int(round(float(g["period_min_s"]) / mix.dt))
    for b in range(seeds.shape[0]):
        s = create_rng(np.uint64(mix64(np.uint64(seeds[b]) ^ GAP_STREAM)))
        u = [uniform01(s) for _ in range(7)]
        if u[0] >= float(g["fraction"]):
            continue
        n, count = int(rows[b]), 2 if u[1] < float(g["two_gaps"]) else 1
        while count and n < count * lo + (count + 1) * keep:
            count -= 1
        if not count:
            continue
        spare = n - count * lo - (count + 1) * keep  # rows free to share out
        length = []
        for j in range(count):
            extra = min(int(u[2 + j] * (hi - lo + 1)), hi - lo, spare)
            length.append(lo + extra)
            spare -= extra
        w = np.array(u[4 : 5 + count]) + 1e-9  # how the rest is shared among observed periods
        obs = keep + np.floor(spare * w / w.sum()).astype(np.int64)
        at = 0
        for j in range(count):
            at += int(obs[j])
            out[b].append((at, at + length[j]))
            at += length[j]
    return out


@njit(cache=True)
def _extra_turns(
    plan: np.ndarray,
    n_s: int,
    dt: float,
    after: int,
    min_range: float,
    own: np.ndarray,
    tgt: np.ndarray,
    clean: np.ndarray,
    turns: np.ndarray,
) -> int:
    """Turn ownship again after its last scripted turn (which ends at row ``after``): from each
    extra turn on, every later step of its path is rotated, so speed and wander are kept.
    Rewrites ``own`` and ``clean`` and lists the turns' (first, last) rows in ``turns``; returns
    their number. Nothing is changed when the new path would pass within ``min_range``."""
    rate = plan[O_RATE]
    if math.isnan(rate):
        return 0
    phi = np.zeros(n_s)
    k, count = after, 0
    for j in range(MOST_EXTRA_TURNS):
        k += int(math.ceil(plan[O_TURNS + 2 * j] / dt))
        angle = plan[O_TURNS + 2 * j + 1]
        rows = int(math.ceil(abs(angle) / (rate * dt)))
        if k + rows >= n_s:
            break
        for i in range(k + 1, n_s):
            phi[i] += angle * min(1.0, (i - k) / rows)
        turns[count, 0], turns[count, 1] = k + 1, k + rows
        k, count = k + rows, count + 1
    if count == 0:
        return 0
    path = np.empty((n_s, 2))
    path[0, 0], path[0, 1] = own[0, 0], own[0, 1]
    for i in range(1, n_s):
        dx, dy = own[i, 0] - own[i - 1, 0], own[i, 1] - own[i - 1, 1]
        c, s = math.cos(phi[i]), math.sin(phi[i])
        path[i, 0] = path[i - 1, 0] + dx * c + dy * s
        path[i, 1] = path[i - 1, 1] - dx * s + dy * c
        if math.hypot(tgt[i, 0] - path[i, 0], tgt[i, 1] - path[i, 1]) < min_range:
            return 0
    for i in range(n_s):
        own[i, 0], own[i, 1] = path[i, 0], path[i, 1]
        clean[i] = bearing_of(tgt[i, 0] - path[i, 0], tgt[i, 1] - path[i, 1])
    return count


@njit(parallel=True, cache=True)
def _fill(
    stream_seed: uint64,
    indices: np.ndarray,
    R: np.ndarray,
    M: np.ndarray,
    rmax: int,
    samples: np.ndarray,
    sigma: np.ndarray,
    redraws: np.ndarray,
    own: np.ndarray,
    tgt: np.ndarray,
    bearing: np.ndarray,
    valid: np.ndarray,
    man: np.ndarray,
    plan: np.ndarray,
) -> None:
    """Whole engagements: the kernel with each engagement's own ranges row, then the extra
    ownship turns, the overlay and the lost bearings where the engagement has them. ``man``:
    rows inside a target manoeuvre (start … end)."""
    for b in prange(indices.shape[0]):
        own_b = np.zeros((rmax, 4))
        tgt_b = np.zeros((rmax, 4))
        bearing_b = np.zeros(rmax)
        valid_b = np.zeros(rmax, dtype=np.bool_)
        clean = np.zeros(rmax)
        white = np.zeros(rmax)
        P = np.full(sc.P_LEN, np.nan)
        tm = np.zeros((sc.MAX_TM, sc.TM_COLS))
        TI = np.full(sc.TI_LEN, -1, dtype=np.int64)
        sp = np.zeros((sc.MAX_TM, 3), dtype=np.int64)
        stats = np.zeros(3)
        redraws[b] = sc.generate_parts_into(
            stream_seed,
            indices[b],
            R[b],
            rmax,
            own_b,
            tgt_b,
            bearing_b,
            valid_b,
            P,
            tm,
            TI,
            sp,
            stats,
            clean,
            white,
        )
        if redraws[b] < 0:
            continue
        n_s = TI[sc.TI_SAMPLES]
        turns = np.full((2 + MOST_EXTRA_TURNS, 2), -1, dtype=np.int64)
        turns[0, 0], turns[0, 1] = TI[sc.TI_TURN_START], TI[sc.TI_ZIG]
        turns[1, 0], turns[1, 1] = TI[sc.TI_TURN2_START], TI[sc.TI_ZIG2]
        extra = _extra_turns(
            plan[b],
            n_s,
            P[sc.P_DT],
            max(TI[sc.TI_ZIG], TI[sc.TI_ZIG2], 0),
            R[b, rg.R_MIN_RANGE],
            own_b,
            tgt_b,
            clean,
            turns[2:],
        )
        if extra > 0:
            for i in range(n_s):
                if valid_b[i]:
                    bearing_b[i] = f32_angle(clean[i] + P[sc.P_SIGMA] * white[i])
        if not np.all(np.isnan(M[b])):
            eng = np.zeros(mm.E_LEN)
            comp = np.zeros((rmax, 4))
            outlier = np.zeros(rmax, dtype=np.bool_)
            mm.apply_mismatch(
                derive_seed(stream_seed, indices[b]),
                M[b],
                n_s,
                P[sc.P_DT],
                P[sc.P_SIGMA],
                clean,
                white,
                valid_b,
                bearing_b,
                eng,
                comp,
                outlier,
            )
        if not math.isnan(plan[b, O_TAIL]):
            tail = int(math.ceil(plan[b, O_TAIL] / P[sc.P_DT]))
            for j in range(turns.shape[0]):
                if turns[j, 0] >= 0:
                    for i in range(turns[j, 0], min(turns[j, 1] + tail + 1, n_s)):
                        valid_b[i] = False
                        bearing_b[i] = 0.0
        samples[b] = n_s
        sigma[b] = P[sc.P_SIGMA]
        for i in range(rmax):
            own[b, i, 0] = own_b[i, 0]
            own[b, i, 1] = own_b[i, 1]
            for c in range(4):
                tgt[b, i, c] = tgt_b[i, c]
            bearing[b, i] = bearing_b[i]
            valid[b, i] = valid_b[i]
        for j in range(max(TI[sc.TI_N_SPANS], 0)):
            for i in range(max(sp[j, 1], 0), min(sp[j, 2] + 1, n_s)):
                man[b, i] = True


def period_features(
    own: np.ndarray,
    bearing: np.ndarray,
    valid: np.ndarray,
    mask: np.ndarray,
    sigma: np.ndarray,
    rows: np.ndarray,
    dt: float,
) -> tuple[np.ndarray, np.ndarray]:
    """([B, R, 9] features, [B] frame rotation) of periods laid out from row 0: ``own``
    [B, R, 2], ``bearing``, ``valid``, ``mask`` [B, R], ``sigma`` and ``rows`` [B]. The one
    place the model's inputs are built: the training stream and ``tma2-tlpredict`` both call
    it."""
    b, r = mask.shape
    t = np.tile(np.arange(r, dtype=np.float64) * dt, (b, 1))
    f7, th = features(t, own, bearing, valid, mask, sigma)
    f = np.zeros((b, r, N_PERIOD_FEATURES), dtype=np.float32)
    f[..., :N_FEATURES] = f7
    f[..., N_FEATURES] = t / T_UNIT * mask
    f[..., N_FEATURES + 1] = (rows.astype(np.float64) * dt / T_UNIT)[:, None] * mask
    return f, th


def inputs_of(periods: list[Period], max_rows: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(features [B, max_rows, 9], mask [B, max_rows], frame rotation [B]) of stored periods:
    bearings, ownship and the stated sigma only (nothing of the target)."""
    n = len(periods)
    own = np.zeros((n, max_rows, 2))
    bearing = np.zeros((n, max_rows))
    valid = np.zeros((n, max_rows), dtype=bool)
    mask = np.zeros((n, max_rows), dtype=bool)
    for i, p in enumerate(periods):
        if p.rows > max_rows:
            raise ValueError(f"period {p.ordinal}: {p.rows} rows, the model reads {max_rows}")
        a, b = p.first, p.first + p.rows
        own[i, : p.rows] = p.own[a:b, 1:3]
        bearing[i, : p.rows] = p.obs[a:b, 1]
        valid[i, : p.rows] = p.obs[a:b, 2] != 0
        mask[i, : p.rows] = True
    sigma = np.array([float(p.meta["parameters"]["noise_sigma_rad"]) for p in periods])
    rows = np.array([p.rows for p in periods], dtype=np.int64)
    dts = {p.dt for p in periods}
    if len(dts) > 1:
        raise ValueError("periods of one batch must share dt")
    f, th = period_features(own, bearing, valid, mask, sigma, rows, dts.pop() if dts else 5.0)
    return f, mask, th


def source_draws(mix: Mix, seeds: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(source [B]: 0 the generator, 1 a real AIS target, 2 its wander twin; bank row [B]),
    from each engagement's own sub-stream, so a mix without ``sources`` is unchanged."""
    n = seeds.shape[0]
    src = mix.raw.get("sources")
    source = np.zeros(n, dtype=np.int64)
    track = np.zeros(n, dtype=np.int64)
    if src is None:
        return source, track
    rows = int(_bank(mix)["tgt"].shape[0])
    a, w = float(src["ais"]), float(src["wander"])
    for b in range(n):
        s = create_rng(np.uint64(mix64(np.uint64(seeds[b]) ^ SOURCE_STREAM)))
        x = uniform01(s)
        source[b] = 1 if x < a else (2 if x < a + w else 0)
        track[b] = min(int(uniform01(s) * rows), rows - 1)
    return source, track


_BANKS: dict[str, dict[str, Any]] = {}


def bank_path(name: str) -> Path:
    """A bank named in a mix file: as given, else in ``$TMA2_BANK_DIR`` (the Modal volume)."""
    p = Path(name)
    if p.exists():
        return p
    d = os.environ.get("TMA2_BANK_DIR")
    if d and (Path(d) / p.name).exists():
        return Path(d) / p.name
    raise FileNotFoundError(f"bank {name} (set TMA2_BANK_DIR)")


def _bank(mix: Mix) -> dict[str, Any]:
    from tma2.real import tbank

    src = mix.raw["sources"]
    key = str(src["bank"])
    if key not in _BANKS:
        b = tbank.load(str(bank_path(key)))
        # A bank rebuilt from the same raw rows differs from the first in its last bits (two
        # rebuilds on CI gave two digests, the same 42,371 periods and 44,968 spans), so a run
        # that cannot reach the first bank may name the digest of the one it built; the run's
        # record must then carry that digest (cputrain.yml copies bank.json into the results).
        if tbank.digest(b) not in (src["bank_sha256"], os.environ.get("TMA2_BANK_ACCEPT")):
            raise ValueError(f"bank {key}: digest does not match the mix file")
        starts = np.searchsorted(b["spans"][:, 0], np.arange(b["tgt"].shape[0] + 1))
        _BANKS[key] = {**b, "span_starts": starts,
                       "engage": json.loads(Path(src["engage"]).read_text()),
                       "R": json.loads(Path(src["ais_ranges"]).read_text()),
                       "Rt": json.loads(Path(src["wander_ranges"]).read_text())}  # fmt: skip
    return _BANKS[key]


def _fill_sources(
    mix: Mix,
    stream_seed: uint64,
    idx: np.ndarray,
    source: np.ndarray,
    track: np.ndarray,
    rmax: int,
    samples: np.ndarray,
    sigma: np.ndarray,
    own: np.ndarray,
    tgt: np.ndarray,
    bearing: np.ndarray,
    valid: np.ndarray,
    man: np.ndarray,
) -> None:
    """The engagements whose source is a banked real track (``real.tengage``), truncated to
    ``rmax`` rows. The engagement's draws come from ``derive_seed(stream seed, index)`` mixed
    with the source stream, so they never repeat a generator engagement's."""
    from tma2.real import tengage

    bk = _bank(mix)
    src = mix.raw["sources"]
    for b in np.flatnonzero(source > 0):
        k = int(track[b])
        s_eng = int(np.uint64(mix64(np.uint64(stream_seed) ^ SOURCE_STREAM)))
        if source[b] == 1:
            sp = bk["spans"][bk["span_starts"][k] : bk["span_starts"][k + 1], 1:]
            e = tengage.real(bk["tgt"][k], sp, int(idx[b]), s_eng, bk["engage"], bk["R"])
        else:
            e = tengage.wander(bk["tgt"][k], int(idx[b]), s_eng, bk["engage"], bk["Rt"],
                               str(src["wander_bank"]))  # fmt: skip
        m = min(int(e["samples"]), rmax)
        samples[b], sigma[b] = m, e["sigma"]
        own[b, :m], tgt[b, :m] = e["own"][:m], e["tgt"][:m]
        bearing[b, :m], valid[b, :m], man[b, :m] = e["bearing"][:m], e["valid"][:m], e["man"][:m]


# An ownship around a banked track turns at 0.5 degrees a second or more (configs/real ranges);
# its legs are straight, so a course rate above this is a turn.
SOURCE_TURN_RATE = math.radians(0.1)


def _lose_in_turns(
    own: np.ndarray, dt: float, tail_s: float, bearing: np.ndarray, valid: np.ndarray
) -> None:
    """Lose the bearings of every ownship turn and of ``tail_s`` after it, the turns read from
    the ownship's own path [S, 2] (an engagement from a source carries no turn table): rows
    where the course of successive steps changes faster than ``SOURCE_TURN_RATE``."""
    d = np.diff(own, axis=0)
    course = np.arctan2(d[:, 0], d[:, 1])
    rate = np.abs(np.angle(np.exp(1j * np.diff(course)))) / dt
    turning = np.zeros(own.shape[0], dtype=np.bool_)
    turning[1:-1] = (rate > SOURCE_TURN_RATE) & (np.hypot(d[1:, 0], d[1:, 1]) > 0)
    rows = np.flatnonzero(turning)
    tail = int(math.ceil(tail_s / dt))
    for run in np.split(rows, np.flatnonzero(np.diff(rows) > 1) + 1):
        if run.size:
            valid[run[0] : run[-1] + tail + 1] = False
            bearing[run[0] : run[-1] + tail + 1] = 0.0


def periods_at(cfg: RegressorConfig, mix: Mix, indices: np.ndarray) -> PeriodTensors:
    """The periods of the given engagement indices of the stream."""
    if mix.rmax > cfg.max_rows:
        raise ValueError(f"an engagement has up to {mix.rmax} rows; max_rows is {cfg.max_rows}")
    idx = np.asarray(indices, dtype=np.int64)
    n, rmax = idx.shape[0], mix.rmax
    seed = np.uint64(cfg.stream_seed)
    seeds, u = _draws(seed, idx)
    family, overlay, R, M = assign(mix, u)
    samples = np.zeros(n, dtype=np.int64)
    sigma = np.zeros(n)
    redraws = np.zeros(n, dtype=np.int64)
    own = np.zeros((n, rmax, 2))
    tgt = np.zeros((n, rmax, 4))
    bearing = np.zeros((n, rmax))
    valid = np.zeros((n, rmax), dtype=np.bool_)
    man = np.zeros((n, rmax), dtype=np.bool_)
    source, track = source_draws(mix, seeds)
    plan = ownship_plan(mix, seeds)
    sim = np.flatnonzero(source == 0)
    if sim.size == n:
        _fill(seed, idx, R, M, rmax, samples, sigma, redraws, own, tgt, bearing, valid, man, plan)
    elif sim.size:
        parts = (samples[sim], sigma[sim], redraws[sim], own[sim], tgt[sim], bearing[sim],
                 valid[sim], man[sim])  # fmt: skip
        _fill(seed, idx[sim], R[sim], M[sim], rmax, *parts, plan[sim])
        for a, v in zip(
            (samples, sigma, redraws, own, tgt, bearing, valid, man), parts, strict=True
        ):
            a[sim] = v
    if sim.size < n:
        _fill_sources(mix, seed, idx, source, track, rmax, samples, sigma, own, tgt, bearing,
                      valid, man)  # fmt: skip
        ext = source > 0
        for b in np.flatnonzero(ext & ~np.isnan(plan[:, O_TAIL])):
            _lose_in_turns(own[b, : samples[b]], mix.dt, float(plan[b, O_TAIL]), bearing[b],
                           valid[b])  # fmt: skip
        family[ext] = len(FAMILIES) - 1 + source[ext]
        overlay[ext] = 0
        M[ext] = np.nan
    bad = np.flatnonzero(redraws < 0)
    if bad.size:
        raise ValueError(
            f"engagement {int(idx[bad[0]])}: no valid geometry after {sc.MAX_REDRAWS} redraws"
        )
    first, rows = _cuts(seeds, samples, int(round(MIN_SECONDS / mix.dt)))
    r = cfg.max_rows
    k = np.arange(r)[None, :]
    mask = k < rows[:, None]
    src = np.minimum(first[:, None] + k, rmax - 1)
    take = np.arange(n)[:, None]
    own_p, tgt_p = own[take, src], tgt[take, src]
    bearing_p, valid_p = bearing[take, src], valid[take, src]
    for i, spans in enumerate(gap_rows(mix, seeds, rows)):
        for g0, g1 in spans:
            valid_p[i, g0:g1] = False
            bearing_p[i, g0:g1] = 0.0
    f, th = period_features(own_p, bearing_p, valid_p, mask, sigma, rows, mix.dt)
    y = targets(own_p, tgt_p, th) * mask[..., None]
    return PeriodTensors(f, y, mask, man[take, src] & mask, idx, first, rows, family, overlay, M)


def batch_at(cfg: RegressorConfig, mix: Mix, update: int) -> PeriodTensors:
    """Update ``update``'s batch of periods (a pure function of the configuration and mix)."""
    return periods_at(cfg, mix, stream_indices(cfg, update))


def monitor(cfg: RegressorConfig, mix: Mix) -> PeriodTensors:
    """The training monitor: ``val_count`` periods of the SAME stream seed, at indices from
    ``monitor_start`` (2^40 by default; training reads from ``stream_start``, far below).
    Never a validation or test seed."""
    return periods_at(cfg, mix, cfg.monitor_start + np.arange(cfg.val_count, dtype=np.int64))


def token_targets(
    x: PeriodTensors, patch: int
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Per token of ``patch`` rows from the period's start: (state target [B, T, 3] at the
    token's last existing row, manoeuvre label [B, T]: any of its rows inside a manoeuvre,
    exists [B, T]: its first row exists, last existing row [B, T])."""
    b, r = x.mask.shape
    t = r // patch
    start = np.arange(t) * patch
    exists = x.mask[:, start]
    last = np.minimum(start[None, :] + patch - 1, np.maximum(x.rows[:, None] - 1, 0))
    y = x.y[np.arange(b)[:, None], last] * exists[..., None]
    label = x.man.reshape(b, t, patch).any(axis=2)
    return y, label.astype(np.float32), exists.astype(np.float32), last
