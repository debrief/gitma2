"""Spec 052, T003: the wander bank and the speed process's fit (development tracks only).

The bank: for every development period with no derived manoeuvre (spec 049's rule), the course
deviation c(t) − c(0) (unwrapped, rad) and the speed ratio v(t) / v(0), at 30 s over two hours:
``real/wander/bank.npy`` [periods, 241, 2] float32, in the order the split yields the periods.
``bank.json`` records the rule, the counts, the array digest and the fitted wander processes:
the course's OU-mix (US1, ``experiments/20261205-wander-dev/summary.json``) and the speed's,
fitted the same way to ln v on the same quiet stretches.

    PYTHONPATH=src python scripts/research/wander_bank.py [--cache <npz>]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wander_char as wc  # noqa: E402

OUT = Path("real/wander")


def _flatten(y: np.ndarray, spans: list[tuple[int, int]]) -> np.ndarray:
    """``y`` with each derived manoeuvre taken out: a straight line across its span and its net
    change removed from everything after it, so what remains is the wander around it."""
    y = y.copy()
    for a, b in spans:
        b = min(b, y.size - 1)
        step = y[b] - y[a]
        y[a : b + 1] = y[a]
        y[b + 1 :] -= step
    return y


def bank_from(recs: list[dict]) -> np.ndarray:
    """Every development period with at most ``MAX_DERIVED`` derived manoeuvres, each taken out
    (version 2: version 1 kept only periods with none, the calmest; on validation days its wander
    twins' 15-minute ranges fell short of real ones, median 1.9° against 2.8°)."""
    from tma2.real.split import MAX_DERIVED

    rows = []
    for r in recs:
        if len(r["spans"]) > MAX_DERIVED:
            continue
        c = _flatten(np.unwrap(r["tgt"][:, 3]), r["spans"])
        lv = _flatten(np.log(r["tgt"][:, 4]), r["spans"])
        rows.append(np.stack([c - c[0], np.exp(lv - lv[0])], axis=1))
    return np.asarray(rows, dtype=np.float32)


def array_digest(a: np.ndarray) -> str:
    h = hashlib.sha256()
    h.update(str(a.dtype).encode() + str(a.shape).encode())
    h.update(np.ascontiguousarray(a).tobytes())
    return h.hexdigest()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default="")
    ap.add_argument("--version", type=int, default=2)
    a = ap.parse_args()
    recs = wc.load(Path(a.cache)) if a.cache else wc.load(Path("/nonexistent/none.npz"))
    if a.version == 3:
        main_v3(recs)
        return
    bank = bank_from(recs)
    OUT.mkdir(parents=True, exist_ok=True)
    np.save(OUT / "bank.npy", bank)

    # Speed: OU-mix on ln v over the same quiet stretches, lags 10 to 90 min.
    sts = [wc.stretches(r) for r in recs]
    sp = [np.stack([x[:, 0], np.log(x[:, 2]), x[:, 2]], axis=1) for s in sts for x in s]
    p_speed = wc.fit("OU", wc.stats(sp), True)
    course = json.loads(Path("experiments/20261205-wander-dev/summary.json").read_text())["fits"][
        "OU-mix"
    ]
    pc = np.array(course["params_all"])
    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True
    ).stdout.strip()
    info = {
        "description": (
            "Spec 052 wander bank, version 2: every development period of spec 049 with at most "
            "10 derived manoeuvres (tma2.real.segment.derive), each manoeuvre taken out (a "
            "straight line across its span, its net change removed after it); course deviation "
            "c(t) - c(0) (rad, unwrapped) and speed ratio v(t)/v(0), 30 s rows over 2 h. Built "
            "by scripts/research/wander_bank.py."
        ),
        "version": 2,
        "shape": list(bank.shape),
        "step_s": wc.STEP_S,
        "array_sha256": array_digest(bank),
        "built_at_commit": commit,
        "course_process": {
            "kind": "OU-mix",
            "sd_rad": float(math.exp(pc[0])),
            "T_s": float(math.exp(pc[1])),
            "log_intensity_sd": float(math.exp(pc[3])),
            "source": "experiments/20261205-wander-dev/summary.json fits.OU-mix",
        },
        "speed_process": {
            "kind": "OU-mix on ln v",
            "sd": float(math.exp(p_speed[0])),
            "T_s": float(math.exp(p_speed[1])),
            "nugget": float(math.exp(p_speed[2])),
            "log_intensity_sd": float(math.exp(p_speed[3])),
        },
    }
    (OUT / "bank.json").write_text(json.dumps(info, indent=1) + "\n")
    print(json.dumps(info, indent=1))


def main_v3(recs: list[dict]) -> None:
    """Version 3, the calibrated bank (spec 052 calibration, owner 2026-12-06): each development
    period's quiet stretches only (``wander_calib.bank_quiet``), so its windows are drawn from
    what the real-track measure reads. Writes ``bank-v3.npy`` and ``bank-v3.json``."""
    import wander_calib

    bank = wander_calib.bank_quiet(recs)
    np.save(OUT / "bank-v3.npy", bank)
    v2 = json.loads((OUT / "bank.json").read_text())
    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True
    ).stdout.strip()
    info = {
        "description": (
            "Spec 052 wander bank, version 3 (calibrated): version 2's development periods, with "
            "every row outside the period's quiet stretches flattened (derived manoeuvres with "
            "60-s margins, and stretches under 15 minutes), so each row is its quiet stretches "
            "spliced end to end. Version 2's windows that crossed a flattened manoeuvre carried "
            "its residue and overshot real wander. Built by scripts/research/wander_bank.py "
            "--version 3; chosen in experiments/20261206-wander-calib/."
        ),
        "version": 3,
        "shape": list(bank.shape),
        "step_s": wc.STEP_S,
        "array_sha256": array_digest(bank),
        "built_at_commit": commit,
        "course_process": v2["course_process"],
        "speed_process": v2["speed_process"],
    }
    (OUT / "bank-v3.json").write_text(json.dumps(info, indent=1) + "\n")
    print(json.dumps(info, indent=1))


if __name__ == "__main__":
    main()
