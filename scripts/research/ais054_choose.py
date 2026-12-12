"""Spec 054 follow-on (development, spent seed 402): choose the model's track or ctl's per period
by how well each fits the bearings.

    python scripts/research/ais054_choose.py --record <validation record> --run <run file> \\
        --data <work dir> --model name=<ckpt>,<config> --out <dir>

For every period: the model's pass-4 direct track and ctl's declared track (stored at every sixth
row, interpolated) are each scored by their bearing residuals on ctl's edited problem (wild
bearings out): the sum of squared normalised residuals over valid rows, divided by the row count.
The chooser takes the model where its mean squared residual is below ctl's times a factor.
Readings: ctl ÷ chooser in range, course and speed, per split and factor. Writes per-period fits and
errors to ``<out>/<split>.<model>.npz`` and the readings to ``<out>/choose.json``. Validation days
only.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ais054_read import EVERY, split_periods, tracks  # noqa: E402
from ais054_smooth import _problem  # noqa: E402
from rf_stage1 import CONTROL, UNDETERMINED, medians, reading  # noqa: E402

from tma2.regress.model import RegressorConfig  # noqa: E402
from tma2.regress.predict import load_model  # noqa: E402
from tma2.timelate.corr import edited  # noqa: E402
from tma2.timelate.score import row_errors, truth_rows  # noqa: E402

FACTORS = (0.8, 0.9, 1.0, 1.1, 1.25, 1.5, 2.0)


def fit(pb: tuple, trk: np.ndarray) -> float:
    t, ox, oy, z, v, sigma = pb
    b = np.arctan2(trk[:, 0] - ox, trk[:, 1] - oy)
    r = ((z - b + np.pi) % (2 * np.pi) - np.pi)[v.astype(bool)] / sigma
    return float(np.mean(r * r)) if r.size else float("nan")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--record", required=True)
    ap.add_argument("--run", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--model", action="append", default=[])
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    torch.set_num_threads(4)
    rec = Path(a.record)
    plan = json.loads((rec / "plan.json").read_text())
    run = json.loads(Path(a.run).read_text())
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    res: dict = {}
    for spec in a.model:
        name, rest = spec.split("=", 1)
        weights, config = rest.split(",")
        raw = json.loads(Path(config).read_text())
        model = load_model(RegressorConfig(**raw.get("config", raw)), Path(weights))
        for split in run["splits"]:
            z = np.load(rec / f"{split}.errors.npz")
            period, bound = z["period"], z["bound"].astype(np.float64)
            det = np.isfinite(bound[:, 0]) & (bound[:, 0] < UNDETERMINED)
            keep = set(np.unique(period).tolist())
            periods = [
                p for p in split_periods(plan, run, split, Path(a.data)) if p.ordinal in keep
            ]
            mt = tracks(model, periods)[-1]
            ctrk = z[f"trk_{CONTROL}"].astype(np.float64)
            ctl = z[f"err_{CONTROL}"].astype(np.float64)
            fm, fc, em = [], [], []
            for p, m in zip(periods, mt, strict=True):
                pb = _problem(p)
                pe, _ = edited(pb)
                n = pb[0].size
                pick = np.arange(0, n, EVERY)
                c = ctrk[period == p.ordinal]
                cf = np.column_stack([np.interp(np.arange(n), pick, c[:, j]) for j in range(4)])
                fm.append(fit(pe, m[:n]))
                fc.append(fit(pe, cf))
                em.append(row_errors(m, truth_rows(p))[::EVERY])
            fm_a, fc_a = np.array(fm), np.array(fc)
            e_m = np.concatenate(em)
            np.savez(out / f"{split}.{name}.npz", fit_model=fm_a, fit_ctl=fc_a, err_model=e_m)
            ords = np.array([p.ordinal for p in periods])
            r: dict = {"model": reading(e_m, ctl, period, bound, det)["control_over_model"],
                       "share_model_fits_better": float(np.mean(fm_a < fc_a)),
                       "fit_ratio_median": float(np.median(fm_a / fc_a))}  # fmt: skip
            for f in FACTORS:
                take = set(ords[fm_a < f * fc_a].tolist())
                rows = np.isin(period, list(take))
                e = np.where(rows[:, None], e_m, ctl)
                rd = reading(e, ctl, period, bound, det)
                r[f"x{f:g}"] = {
                    "share_model": len(take) / len(ords),
                    "range": rd["control_over_model"],
                    "course": rd["control_over_model_course"],
                    "speed": rd["control_over_model_speed"],
                }
            # oracle: the better of the two per period by median range error (hindsight)
            mc = np.asarray(medians(ctl[:, 0], period, det))
            mm = np.asarray(medians(e_m[:, 0], period, det))
            r["oracle_share_model"] = float(np.nanmean(mm < mc))
            res[f"{split}/{name}"] = r
            print(split, name, {k: (round(v["range"]["ratio"], 3), round(v["speed"]["ratio"], 3),
                                    round(v["share_model"], 2))
                                for k, v in r.items() if k.startswith("x")},
                  "fits-better", round(r["share_model_fits_better"], 2), flush=True)  # fmt: skip
    (out / "choose.json").write_text(json.dumps(res, indent=1) + "\n")


if __name__ == "__main__":
    main()
