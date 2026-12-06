"""Spec 052, calibration (owner 2026-12-06, "Calibrate the wander twin"): development days only.

The v2 bank overshoots real wander. Its windows away from flattened manoeuvres match real quiet
stretches; windows that cross one carry the flattening's residue. Candidates widen each derived
manoeuvre's span by ``pad`` rows of 30 s before flattening (``pad`` 0 is v2), or scale v2's
deviations by ``s``. Each candidate's wander twins are compared with the real tracks of the same
development periods (spent seed 348) by the course range over 15-minute windows inside quiet
stretches, the measure that showed the overshoot on validation days. No estimator runs.

    PYTHONPATH=src python scripts/research/wander_calib.py --cache <npz> --out <json>
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wander_char as wc  # noqa: E402
import wander_twin_check as wtc  # noqa: E402

from tma2.real import engage, split  # noqa: E402
from tma2.real.wander import wander_twin  # noqa: E402

QS = (0.1, 0.25, 0.5, 0.75, 0.9)


def _merge(spans: list[tuple[int, int]], pad: int, n: int) -> list[tuple[int, int]]:
    out: list[tuple[int, int]] = []
    for a, b in sorted((max(0, a - pad), min(n - 1, b + pad)) for a, b in spans):
        if out and a <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], b))
        else:
            out.append((a, b))
    return out


def bank_pad(recs: list[dict[str, Any]], pad: int) -> np.ndarray:
    """Version 2's bank with each derived span widened by ``pad`` rows before flattening."""
    import wander_bank as wb

    rows = []
    for r in recs:
        if len(r["spans"]) > split.MAX_DERIVED:
            continue
        sp = _merge(r["spans"], pad, len(r["tgt"]))
        c = wb._flatten(np.unwrap(r["tgt"][:, 3]), sp)
        lv = wb._flatten(np.log(r["tgt"][:, 4]), sp)
        rows.append(np.stack([c - c[0], np.exp(lv - lv[0])], axis=1))
    return np.asarray(rows, dtype=np.float32)


def bank_quiet(recs: list[dict[str, Any]], min_s: float = 900.0) -> np.ndarray:
    """Only quiet stretches kept: every row outside ``wc.stretches`` (derived spans with their
    60-s margins, and stretches shorter than ``min_s``) is flattened, so a row is its period's
    quiet stretches spliced end to end, each continuing from where the last one ended."""
    import wander_bank as wb

    rows = []
    old = wc.MIN_STRETCH_S
    wc.MIN_STRETCH_S = min_s
    for r in recs:
        if len(r["spans"]) > split.MAX_DERIVED:
            continue
        n = len(r["tgt"])
        t0 = r["tgt"][0, 0]
        ok = np.zeros(n, bool)
        for x in wc.stretches(r):
            a = int(round((x[0, 0] - t0) / wc.STEP_S))
            ok[a : a + len(x)] = True
        sp, i = [], 0
        while i < n:
            if ok[i]:
                i += 1
                continue
            j = i
            while j + 1 < n and not ok[j + 1]:
                j += 1
            sp.append((max(0, i - 1), j + 1 if j + 1 < n else j))
            i = j + 1
        c = wb._flatten(np.unwrap(r["tgt"][:, 3]), sp)
        lv = wb._flatten(np.log(r["tgt"][:, 4]), sp)
        rows.append(np.stack([c - c[0], np.exp(lv - lv[0])], axis=1))
    wc.MIN_STRETCH_S = old
    return np.asarray(rows, dtype=np.float32)


def scaled(bank: np.ndarray, s: float) -> np.ndarray:
    out = bank.copy()
    out[:, :, 0] *= s
    out[:, :, 1] = np.exp(s * np.log(bank[:, :, 1]))
    return out


def ranges15(recs: list[dict[str, Any]]) -> np.ndarray:
    wc.MIN_STRETCH_S = 900.0
    sts = [x for r in recs for x in wc.stretches(r)]
    out = wc.stretch_window_ranges(sts, 15)
    wc.MIN_STRETCH_S = 1200.0
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", required=True)
    ap.add_argument("--stride", type=int, default=10)
    ap.add_argument("--count", type=int, default=120)
    ap.add_argument("--out", required=True)
    ap.add_argument("--split", default="development")
    ap.add_argument("--engage", default="configs/real/engage.json")
    ap.add_argument("--pads", default="0,2,4,6,10")
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--twin-ranges", default="", help="the twins' plan from this ranges file")
    ap.add_argument("--bank3", action="store_true", help="also the committed version 3 bank")
    ap.add_argument("--scales", default="0.6,0.75")
    a = ap.parse_args()
    recs = wc.load(Path(a.cache))
    cfg = json.loads(Path(a.engage).read_text())
    R = json.loads(Path(cfg["target_ranges"]).read_text())
    seed = int(cfg["seed"])
    Rt = json.loads(Path(a.twin_ranges).read_text()) if a.twin_ranges else R
    v2 = bank_pad(recs, 0)
    cands_q = {"quiet": bank_quiet(recs)} if a.quiet else {}
    cands: dict[str, np.ndarray] = {
        f"pad{p}": bank_pad(recs, p) for p in [int(x) for x in a.pads.split(",") if x]
    }
    cands.update(cands_q)
    if a.bank3:
        from tma2.real.wander import load_bank

        cands["v3"] = load_bank("real/wander/bank-v3.npy")[0]
    for s in [float(x) for x in a.scales.split(",") if x]:
        cands[f"scale{s}"] = scaled(v2, s)
    periods = [(o, tp) for o, tp in split.track_periods(a.split, 0, a.count, stride=a.stride)]
    real_recs, twin_recs = [], []
    keep = []
    for o, tp in periods:
        real, twin = engage.engage(tp, o, seed, cfg, R)
        if len(real.meta["manoeuvres"]) > split.MAX_DERIVED:
            continue
        keep.append((o, tp))
        real_recs.append(wtc.rec_of(real.tgt))
        if a.twin_ranges:
            twin = engage.engage(tp, o, seed, cfg, Rt)[1]
        twin_recs.append(wtc.rec_of(twin.tgt))
    rr = ranges15(real_recs)
    out: dict[str, Any] = {
        "split": a.split,
        "seed": seed,
        "stride": a.stride,
        "periods": len(keep),
        "quantiles": list(QS),
        "real": {"range15": [wc.q(rr, u) for u in QS], "windows": int(rr.size)},
        "twin_ranges": a.twin_ranges or cfg["target_ranges"],
        "real_derived_mean": float(np.mean([len(r["spans"]) for r in real_recs])),
        "twin_derived_mean": float(np.mean([len(r["spans"]) for r in twin_recs])),
        "candidates": {},
    }
    lq = np.log(np.maximum([wc.q(rr, u) for u in QS], 0.05))
    for name, bank in cands.items():
        wr = [wtc.rec_of(wander_twin(tp, o, seed, cfg, Rt, bank=bank).tgt) for o, tp in keep]
        x = ranges15(wr)
        qx = [wc.q(x, u) for u in QS]
        dist = float(np.sqrt(np.mean((np.log(np.maximum(qx, 0.05)) - lq) ** 2)))
        out["candidates"][name] = {
            "range15": qx,
            "log_quantile_rms": dist,
            "derived_mean": float(np.mean([len(r["spans"]) for r in wr])),
            "windows": int(x.size),
        }
        print(name, np.round(qx, 2), round(dist, 3), flush=True)
    print("real", np.round(out["real"]["range15"], 2))
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
