"""Note 20, design A: read the judge against ctl on stored tracks (development only).

    python scripts/research/s20_read.py --record <dir> --splits real-val cal-val man2 shift \
        [--base ctl-d1-q0.01] --out <dir>/s20-read.json

For each split, ``<split>.errors.npz`` (the time-late record, every period's track stored) and
``<split>.judge.npz`` (``tma2.s20.apply``). Paired per-period readings on determined rows
(range bound under 0.5), from ``rf_stage1.reading``: base ÷ judged (above 1: the judge better),
in range, course and speed, by thirds of the bound. Two controls: the base itself (ctl's own
velocity) and the base's positions read out like the judge's (velocity by differences, the fair
control for course and speed).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rf_stage1 import reading  # noqa: E402


def one(rec: Path, judge: Path, base: str) -> dict:
    z = np.load(rec)
    j = np.load(judge)
    if not np.array_equal(z["period"], z["trk_period"]) or not np.array_equal(
        z["period"], j["period"]
    ):
        raise SystemExit(f"{rec}: stored tracks do not cover every scored row")
    per, bound = z["period"], z["bound"]
    det = np.isfinite(bound[:, 0]) & (bound[:, 0] < 0.5)
    ctl = z[f"err_{base}"]
    have = np.isin(per, np.unique(per[np.isfinite(j["err_max"][:, 0])]))
    keep = det & have
    out = {"periods": int(np.unique(per[keep]).size), "c_best": np.quantile(j["c_best"], [
        0.1, 0.5, 0.9]).tolist()}  # fmt: skip
    for k in ("max", "mean"):
        e = j[f"err_{k}"]
        out[f"{base}/{k}"] = reading(e, ctl, per, bound, keep)
        out[f"fd/{k}"] = reading(e, j["err_base_fd"], per, bound, keep)
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--record", required=True)
    ap.add_argument("--splits", nargs="+", required=True)
    ap.add_argument("--base", default="ctl-d1-q0.01")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    d = Path(a.record)
    res = {s: one(d / f"{s}.errors.npz", d / f"{s}.judge.npz", a.base) for s in a.splits}
    Path(a.out).write_text(json.dumps(res, indent=1) + "\n")
    for s, r in res.items():
        for k in (f"{a.base}/max", f"{a.base}/mean", "fd/mean"):
            c = r[k]
            print(f"{s:9s} {k:22s} range {c['control_over_model']['ratio']:.3f} "
                  f"[{c['control_over_model']['lo']:.3f}, {c['control_over_model']['hi']:.3f}] "
                  f"med {c['control_over_model']['median']:.3f}  course "
                  f"{c['control_over_model_course']['ratio']:.3f}  speed "
                  f"{c['control_over_model_speed']['ratio']:.3f}  thirds "
                  + " ".join(f"{t['ratio']:.2f}" for t in c["thirds"]))  # fmt: skip


if __name__ == "__main__":
    main()
