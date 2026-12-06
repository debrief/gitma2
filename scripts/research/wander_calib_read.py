"""Spec 052 calibration: each system's errors on real tracks over each kind of twin, paired per
period, day bootstrap (spec 049's ``ratio``). Kinds: Annex B twins, wander twins with the
version 2 bank, and with the calibrated version 3 bank.

    PYTHONPATH=src python scripts/research/wander_calib_read.py <run dir> --out <json> \
        [--suffix val] [--split validation] [--stride 12]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wander_dev_read as w  # noqa: E402

from tma2.real.split import MAX_DERIVED  # noqa: E402
from tma2.real.study import _Z, days_of, period_medians, ratio  # noqa: E402

KINDS = ("real", "twin", "wander", "wander3", "fitted", "fitted3", "cal")
SYSTEMS = ("ctl-d1-q0.01", "c2", "imm", "ekf")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("run", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--suffix", default="val")
    ap.add_argument("--split", default="validation")
    ap.add_argument("--stride", type=int, default=12)
    ap.add_argument("--source", default="049")
    a = ap.parse_args()
    kinds = [k for k in KINDS if (a.run / f"{k}-{a.suffix}.errors.npz").exists()]
    data = {k: w.load(a.run, k, a.suffix) for k in kinds}
    rt = {r["ordinal"]: len(r["true"]) for r in data["real"][1]}
    ords = set.intersection(*[{r["ordinal"] for r in data[k][1]} for k in kinds])
    ords = {o for o in ords if rt[o] <= MAX_DERIVED}
    for k in kinds:
        w.keep(*data[k], ords)
    M = {}
    for k in kinds:
        ids, M[k], _ = period_medians(_Z(data[k][0]))
    days = days_of(a.split, int(ids.max()) + 1, a.stride, source=a.source)[ids]
    out: dict[str, Any] = {"periods": len(ords), "kinds": kinds, "ratios": {}}
    for s in SYSTEMS:
        if s not in M["real"]:
            continue
        for y in kinds[1:]:
            for q, i in (("range", 0), ("course", 1), ("speed", 2)):
                r = ratio(M["real"][s][:, i], M[y][s][:, i], days)
                out["ratios"][f"{s} real/{y} {q}"] = r
                if q == "range" or s == SYSTEMS[0]:
                    g, (lo, hi) = r["geometric_mean"], r["interval"]
                    print(f"{s:14s} real/{y:8s} {q:6s} {g:.2f} [{lo:.2f}, {hi:.2f}]")
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
