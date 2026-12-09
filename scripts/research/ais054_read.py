"""Spec 054: the overnight AIS models' own tracks against ctl, paired per period (development).

    python scripts/research/ais054_read.py --record <timelate results dir> --data <work dir> \\
        --model big-s1=<ckpt>,configs/regress/ais-big-s1.json ... --out experiments/<id>

The record is a time-late run storing ctl's errors for every period (``<split>.errors.npz``, plan
``configs/timelate/tl-054-val.json``). Each split's periods are rebuilt here exactly as
``tma2-tlsolve`` built them (real targets and wander twins from the sprint pool, Annex B from the
plan's ranges and the run's seed), checked against the record's period column, run through each
model on CPU (every pass) and scored with the time-late scorer's own row errors. Readings: ctl ÷
model in range, course and speed and in range by thirds of the bound (``rf_stage1.reading``).
Validation days only; the sprint pool's test days are never read here.
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rf_stage1 import CONTROL, UNDETERMINED, efficiency, medians, paired, reading  # noqa: E402

OTHERS = (
    "c2",
    "history-fixed",
    "ctl",
    "ais-smooth",
)  # C'' as a track, the true-structure reference, ctl undeclared, the AIS-fitted smoother

from tma2.regress.model import RegressorConfig  # noqa: E402
from tma2.regress.period_data import inputs_of  # noqa: E402
from tma2.regress.predict import load_model  # noqa: E402
from tma2.timelate.learned import direct_track  # noqa: E402
from tma2.timelate.periods import iter_periods  # noqa: E402
from tma2.timelate.score import row_errors, truth_rows  # noqa: E402

EVERY = 6


def split_periods(plan: dict, run: dict, split: str, work: Path) -> list:
    s, n = plan["splits"][split], int(run["splits"][split]["periods"])
    start = int(run["splits"][split].get("start", 0))
    if s.get("real"):
        from tma2.real.split import periods

        r = s["real"]
        e = json.loads(Path(r["engage"]).read_text())
        R = json.loads(Path(e["target_ranges"]).read_text())
        return periods(r["split"], r["kind"], start, n, e, R, int(r.get("stride", 1)),
                       str(r.get("source", "049")), r.get("bank"), r.get("twin_ranges"))  # fmt: skip
    import subprocess

    out = work / split
    pack = out / f"{plan['data_split']}.f32pack"
    if not pack.exists():
        subprocess.run([sys.executable, "-m", "tma2.cli.generate", "--seed", str(run["seed"]),
                        "--count", str(run["count"]), "--ranges", s["ranges"], "--heldout-ranges",
                        s["heldout_ranges"], "--format", "f32pack", "--out", str(out),
                        "--allow-dirty"], check=True)  # fmt: skip
    return list(iter_periods(str(pack), start, n))


def tracks(model: torch.nn.Module, periods: list, batch: int = 8) -> list[list[np.ndarray]]:
    """Per pass, per period: the direct track [rows, 4] (x, y, vx, vy). A period one row longer
    than the model reads (real periods: 1,441 rows) is read on its first max_rows rows and its
    last row carried on at the last velocity."""
    cfg = model.cfg
    out: list[list[np.ndarray]] = []
    for s in range(0, len(periods), batch):
        full = periods[s : s + batch]
        part = [dataclasses.replace(p, rows=min(p.rows, cfg.max_rows)) for p in full]
        f, mask, _ = inputs_of(part, cfg.max_rows)
        with torch.no_grad():
            ft, mt = torch.from_numpy(f), torch.from_numpy(mask)
            passes = (
                model.forward_passes(ft, mt) if cfg.passes > 1 else [model.forward_all(ft, 0, mt)]
            )
        for k, (mean, _lv, _lg) in enumerate(passes):
            if len(out) <= k:
                out.append([])
            for i, (p, q) in enumerate(zip(full, part, strict=True)):
                t = -(-q.rows // cfg.patch_rows)
                trk = direct_track(mean[i, :t].numpy(), q, cfg.patch_rows)
                while trk.shape[0] < p.rows:
                    last = trk[-1].copy()
                    last[:2] += last[2:] * p.dt
                    trk = np.vstack([trk, last])
                out[k].append(trk)
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--record", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--model", action="append", default=[])
    ap.add_argument("--out", required=True)
    ap.add_argument("--splits", default="")
    ap.add_argument("--run", default="", help="the run file (a merged record has none)")
    ap.add_argument("--extra", default="", help="a folder of <split>.npz with more err_ arrays")
    a = ap.parse_args()
    torch.set_num_threads(4)
    rec = Path(a.record)
    plan = json.loads((rec / "plan.json").read_text())
    run = json.loads((Path(a.run) if a.run else rec / "run.json").read_text())

    def load(spec: str) -> tuple[str, torch.nn.Module]:
        name, rest = spec.split("=", 1)
        weights, config = rest.split(",")
        raw = json.loads(Path(config).read_text())
        return name, load_model(RegressorConfig(**raw.get("config", raw)), Path(weights))

    models = [load(s) for s in a.model]
    Path(a.out).mkdir(parents=True, exist_ok=True)
    res: dict[str, dict] = {}
    for split in a.splits.split(",") if a.splits else list(run["splits"]):
        z = dict(np.load(rec / f"{split}.errors.npz"))
        if a.extra:
            x = np.load(Path(a.extra) / f"{split}.npz")
            if not np.array_equal(x["period"], z["period"]):
                raise SystemExit(f"{split}: the extra errors are not the record's rows")
            z.update({k: x[k] for k in x.files if k.startswith("err_")})
        period, bound = z["period"], z["bound"].astype(np.float64)
        det = np.isfinite(bound[:, 0]) & (bound[:, 0] < UNDETERMINED)
        periods = split_periods(plan, run, split, Path(a.data))
        periods = [p for p in periods if p.ordinal in set(np.unique(period).tolist())]
        truth = [truth_rows(p) for p in periods]
        owner = np.concatenate([np.full(len(range(0, p.rows, EVERY)), p.ordinal) for p in periods])
        if not np.array_equal(owner, period):
            raise SystemExit(f"{split}: the periods built here are not the record's")
        ctl = z[f"err_{CONTROL}"].astype(np.float64)
        r: dict[str, dict] = {CONTROL: {"efficiency": efficiency(ctl, bound, det)}}
        if "err_ais-smooth" in z:
            r["ais-smooth"] = reading(
                z["err_ais-smooth"].astype(np.float64), ctl, period, bound, det
            )
        for name, model in models:
            for k, trk in enumerate(tracks(model, periods)):
                e = np.concatenate(
                    [row_errors(t, tr)[::EVERY] for t, tr in zip(trk, truth, strict=True)]
                )
                rd = reading(e, ctl, period, bound, det)
                mm = medians(e[:, 0], period, det)
                rd["others_over_model"] = {
                    o: paired(medians(z[f"err_{o}"][:, 0].astype(np.float64), period, det), mm)
                    for o in OTHERS
                    if f"err_{o}" in z
                }
                r[f"{name}/pass{k + 1}"] = rd
                np.save(Path(a.out) / f"{split}.{name}.pass{k + 1}.npy", e.astype(np.float32))
        res[split] = r
        print(split, {k: round(v["control_over_model"]["ratio"], 3) for k, v in r.items()
                      if "control_over_model" in v}, flush=True)  # fmt: skip
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "summary.json").write_text(json.dumps(res, indent=1) + "\n")


if __name__ == "__main__":
    main()
