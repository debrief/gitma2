"""Spec 054: the classical AIS-fitted smoother (`ais-smooth`) on the validation record (development).

    python scripts/research/ais054_smooth.py --record <timelate results dir> --run <run file> \\
        --data <work dir> --out <dir> [--splits real-val,...] [--jobs 4]

``ais-smooth`` (``timelate.aissmooth``, branch claude/project-thread-w0aefx at 87c39abb; code
sha256 0a464fc3..., settings ``configs/timelate/aissmooth.json`` sha256 8b684858...) starts from
``ctl``'s declared track on ``ctl``'s own problem (wild bearings edited, effective sd where its
correlation estimate says so). The record stores ``ctl``'s declared track at every sixth row only,
so the start here is that track interpolated linearly to every row (a departure from
``aissmooth.system``, which starts from the full track; the smoother iterates to its own MAP from
there). Writes ``<split>.npz`` with ``err_ais-smooth`` aligned to the record's rows and the start's
own errors as a check against the record. Validation days only.
"""

from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ais054_read import EVERY, split_periods  # noqa: E402

CONTROL = "ctl-d1-q0.01"
PARAMS = "configs/timelate/aissmooth.json"


def _problem(x):  # as timelate.run15._problem
    a, b = x.first, x.first + x.rows
    t = x.own[a:b, 0].astype(np.float64) - float(x.own[a, 0])
    ox, oy = x.own[a:b, 1].astype(np.float64), x.own[a:b, 2].astype(np.float64)
    z, v = x.obs[a:b, 1].astype(np.float64), x.obs[a:b, 2] != 0
    return (t, ox, oy, z, v, float(x.meta["parameters"]["noise_sigma_rad"]))


def one(args: tuple) -> tuple[np.ndarray, np.ndarray, dict]:
    import torch

    from tma2.timelate.aissmooth import Params, smooth
    from tma2.timelate.corr import MIN_SHARE, edited, effective, estimate
    from tma2.timelate.score import row_errors, truth_rows

    torch.set_num_threads(1)
    x, trk = args
    pb = _problem(x)
    n = pb[0].size
    pick = np.arange(0, n, EVERY)
    start = np.column_stack([np.interp(np.arange(n), pick, trk[:, j]) for j in range(4)])
    truth = truth_rows(x)
    pe, _ = edited(pb)
    sh, tau = estimate(pe)
    px = effective(pe, sh, tau) if sh >= MIN_SHARE else pe
    xs, note = smooth(px, start, Params.load(PARAMS))
    return row_errors(xs, truth)[pick], row_errors(start, truth)[pick], note


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--record", required=True)
    ap.add_argument("--run", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--splits", default="")
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args()
    rec = Path(a.record)
    plan = json.loads((rec / "plan.json").read_text())
    run = json.loads(Path(a.run).read_text())
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for split in a.splits.split(",") if a.splits else list(run["splits"]):
        z = np.load(rec / f"{split}.errors.npz")
        period = z["period"]
        if not np.array_equal(z["trk_period"], period):
            raise SystemExit(f"{split}: stored tracks do not cover the scored rows")
        keep = set(np.unique(period).tolist())
        periods = [p for p in split_periods(plan, run, split, Path(a.data)) if p.ordinal in keep]
        trk = z[f"trk_{CONTROL}"].astype(np.float64)
        work = [(p, trk[period == p.ordinal]) for p in periods]
        with ProcessPoolExecutor(a.jobs) as ex:
            res = list(ex.map(one, work, chunksize=1))
        err = np.concatenate([r[0] for r in res])
        chk = np.concatenate([r[1] for r in res])
        ref = z[f"err_{CONTROL}"].astype(np.float64)
        ok = np.isfinite(ref[:, 0]) & np.isfinite(chk[:, 0])
        gap = float(np.max(np.abs(chk[ok, :3] - ref[ok, :3]))) if ok.any() else float("nan")
        np.savez(out / f"{split}.npz", period=period, **{"err_ais-smooth": err})
        notes = [r[2] for r in res]
        (out / f"{split}.json").write_text(json.dumps({"start_check_max_abs": gap,
                                                       "notes": notes}) + "\n")  # fmt: skip
        print(split, "start check", gap, flush=True)


if __name__ == "__main__":
    main()
