"""Spec 054 follow-on (development, spent seed 402): spec 050's classical read-out on the AIS
models. The arc model with Annex B's prior fitted at the manoeuvres read from the model's
manoeuvre probability (thresholds 0.3/0.5/0.7), started from the model's track, on ctl's edited
problem; the model's own track where the fit fails or is not acceptable
(``run3.refit_acceptable``). Same as ``rf_readout.py``'s ``arc-pT``, on this record's periods.

``gate-pT`` (spec 054 re-test): ctl's own stored track where that arc fit is accepted, the model's
own track where it is refused. The fit's acceptability is the gate; nothing learned decides it.

    python scripts/research/ais054_arc.py --record <validation record> --run <run file> \\
        --data <work dir> --model name=<ckpt>,<config> --out <dir> [--splits man2] [--jobs 4]
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ais054_read import EVERY, split_periods  # noqa: E402
from ais054_smooth import _problem  # noqa: E402
from rf_readout import PLAN, THRESHOLDS, model_outputs  # noqa: E402
from rf_stage1 import CONTROL, UNDETERMINED, reading  # noqa: E402

from tma2.regress.model import RegressorConfig  # noqa: E402
from tma2.regress.predict import load_model  # noqa: E402


def one(args: tuple) -> dict:
    from tma2.timelate.corr import MIN_SHARE, edited, effective, estimate
    from tma2.timelate.learned import arc_readout, spans_from_logit, token_times
    from tma2.timelate.prior import ManoeuvrePrior
    from tma2.timelate.run3 import refit_acceptable
    from tma2.timelate.score import row_errors, truth_rows

    torch.set_num_threads(1)
    x, direct, prob, patch = args
    plan = json.loads(Path(PLAN).read_text())
    prior = ManoeuvrePrior.from_ranges(json.loads(Path(plan["prior"]).read_text()), 3)
    pb = _problem(x)
    n = pb[0].size
    while direct.shape[0] < n:  # real periods: one row past the model's window
        last = direct[-1].copy()
        last[:2] += last[2:] * x.dt
        direct = np.vstack([direct, last])
    pe, _ = edited(pb)
    share, tau = estimate(pe)
    px = effective(pe, share, tau) if share >= MIN_SHARE else pe
    tok = token_times(min(x.rows, prob.size * patch), x.dt, patch)
    tr = truth_rows(x)
    out = {"own": row_errors(direct, tr)[::EVERY], "fell": []}
    for th in THRESHOLDS:
        name = f"arc-p{th:g}"
        spans = spans_from_logit(prob, tok, threshold=th)
        try:
            fit, _k, _e = arc_readout(px, direct, spans, prior)
            if not refit_acceptable(px, fit, direct, prior):
                raise ValueError("not acceptable")
            trk = fit.states
        except ValueError:
            trk = direct
            out["fell"].append(name)
        out[name] = row_errors(trk, tr)[::EVERY]
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--record", required=True)
    ap.add_argument("--run", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--splits", default="")
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args()
    torch.set_num_threads(4)
    rec = Path(a.record)
    plan = json.loads((rec / "plan.json").read_text())
    run = json.loads(Path(a.run).read_text())
    name, rest = a.model.split("=", 1)
    weights, config = rest.split(",")
    raw = json.loads(Path(config).read_text())
    model = load_model(RegressorConfig(**raw.get("config", raw)), Path(weights))
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    res = {}
    for split in a.splits.split(",") if a.splits else list(run["splits"]):
        z = np.load(rec / f"{split}.errors.npz")
        period, bound = z["period"], z["bound"].astype(np.float64)
        det = np.isfinite(bound[:, 0]) & (bound[:, 0] < UNDETERMINED)
        keep = set(np.unique(period).tolist())
        periods = [p for p in split_periods(plan, run, split, Path(a.data)) if p.ordinal in keep]
        part = [dataclasses.replace(p, rows=min(p.rows, model.cfg.max_rows)) for p in periods]
        mo = model_outputs(model, part)
        work = [(p, d.astype(np.float64), pr, model.cfg.patch_rows)
                for p, (d, pr) in zip(periods, mo, strict=True)]  # fmt: skip
        with ProcessPoolExecutor(a.jobs) as ex:
            got = list(ex.map(one, work, chunksize=1))
        ctl = z[f"err_{CONTROL}"].astype(np.float64)
        r = {}
        at = np.cumsum([0] + [g["own"].shape[0] for g in got])
        if at[-1] != ctl.shape[0]:
            raise SystemExit(f"{split}: {at[-1]} model rows against {ctl.shape[0]} in the record")
        for g, i, j in zip(got, at[:-1], at[1:], strict=True):
            for t in THRESHOLDS:  # gate-pT: ctl where the arc fit is accepted, else the model
                fell = f"arc-p{t:g}" in g["fell"]
                g[f"gate-p{t:g}"] = g["own"] if fell else ctl[i:j]
        names = ("own", *(f"arc-p{t:g}" for t in THRESHOLDS), *(f"gate-p{t:g}" for t in THRESHOLDS))
        for sysname in names:
            e = np.concatenate([g[sysname] for g in got])
            np.save(out / f"{split}.{name}.{sysname}.npy", e.astype(np.float32))
            rd = reading(e, ctl, period, bound, det)
            r[sysname] = {k: rd[k] for k in ("control_over_model", "control_over_model_course",
                                             "control_over_model_speed", "thirds")}  # fmt: skip
            r[sysname]["fell"] = sum(sysname.replace("gate", "arc") in g["fell"] for g in got)
            print(split, name, sysname, *[round(rd[k]["ratio"], 3) for k in
                  ("control_over_model", "control_over_model_course", "control_over_model_speed")],
                  "fell", r[sysname]["fell"], flush=True)  # fmt: skip
        res[split] = r
    (out / f"arc-{name}.json").write_text(json.dumps(res, indent=1) + "\n")


if __name__ == "__main__":
    main()
