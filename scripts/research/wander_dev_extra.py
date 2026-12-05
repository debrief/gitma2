"""Spec 052, T007 beside the rule: ``ctl``'s errors across the three kinds of target (real ÷
Annex B twin, real ÷ wander twin, wander ÷ Annex B twin), the true-history reference's
efficiency on each kind, and the size of ``ctl-w``'s wander factor (from each period's note).

    PYTHONPATH=src python scripts/research/wander_dev_extra.py <run dir> --out <json>
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wander_dev_read as w  # noqa: E402

from tma2.real.split import MAX_DERIVED  # noqa: E402
from tma2.real.study import _Z, days_of, efficiency, period_medians, ratio  # noqa: E402

C = "ctl-d1-q0.01"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("run", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    data = {k: w.load(a.run, k) for k in w.KINDS}
    rt = {r["ordinal"]: len(r["true"]) for r in data["real"][1]}
    ords = set.intersection(*[{r["ordinal"] for r in data[k][1]} for k in w.KINDS])
    ords = {o for o in ords if rt[o] <= MAX_DERIVED}
    for k in w.KINDS:
        w.keep(*data[k], ords)
    M = {}
    for k in w.KINDS:
        ids, M[k], _ = period_medians(_Z(data[k][0]))
    days = days_of("validation", int(ids.max()) + 1, 12)[ids]
    out: dict[str, object] = {}
    for x, y in (("real", "twin"), ("real", "wander"), ("wander", "twin")):
        for q, i in (("range", 0), ("course", 1), ("speed", 2)):
            out[f"ctl {x}/{y} {q}"] = ratio(M[x][C][:, i], M[y][C][:, i], days)
    for k in w.KINDS:
        e = efficiency(_Z(data[k][0]), "history-fixed")
        out[f"eff history-fixed {k}"] = float(np.nanmedian(e))
    notes = [r["wander"] for r in data["real"][1] if "wander" in r]
    for s in ("ctl-w-k0.5", "ctl-w-k1", "ctl-w-k2"):
        got = [n[s] for n in notes if n.get(s)]
        out[f"{s} notes"] = {
            f"{f}_median": float(np.median([g[f] for g in got]))
            for f in ("rank", "largest_sv", "logdet_extra")
        }
    a.out.write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1)[:2000])


if __name__ == "__main__":
    main()
