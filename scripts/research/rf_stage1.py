"""Stage 1 of spec 050: a model's own track on spent seed 341's periods, read against the
stored control (protocol ``configs/rf/stage1.json``). A development reading.

For each split it regenerates the split of spec 016's test run, cuts the same periods, runs each
model on CPU (every pass of a refining model), scores the direct track with the time-late
scorer's own row errors and joins them with the record's rows (``<split>.errors.npz`` of
``results/timelate-tl-e-test-43563825793``: the bound, the control's errors). With
``--check name=weights,config`` a model whose errors the record holds (``learned-s1``) is run
through the same path and compared with the stored errors first.

    python scripts/research/rf_stage1.py --record <dir with errors.npz> --data <work dir> \\
        --model geo=<ckpt>,<plan> --model twin=<ckpt>,<plan> \\
        --check learned-s1=<ckpt>,configs/regress/tlm-s1.json --out experiments/<id>
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
import torch

from tma2.regress.model import RegressorConfig
from tma2.regress.period_data import inputs_of
from tma2.regress.predict import load_model
from tma2.timelate.learned import direct_track
from tma2.timelate.periods import iter_periods
from tma2.timelate.score import row_errors, truth_rows

SEED, COUNT, EVERY = 341, 1350, 6
SPLITS = {
    "quiet": ("configs/timelate/tl-quiet-ranges.json", 300),
    "man2": ("configs/timelate/tl-ranges.json", 400),
}
HELDOUT = "configs/timelate/tl-heldout.json"
CONTROL = "ctl-d1-q0.01"
UNDETERMINED, Q = 0.5, 0.6744897501960817
FLOOR, CEILING = 1e-4, 1e2


def generate(split: str, work: Path) -> Path:
    out = work / split
    pack = out / "train.f32pack"
    if not pack.exists():
        cmd = [sys.executable, "-m", "tma2.cli.generate", "--seed", str(SEED), "--count",
               str(COUNT), "--ranges", SPLITS[split][0], "--heldout-ranges", HELDOUT,
               "--format", "f32pack", "--out", str(out), "--allow-dirty"]  # fmt: skip
        subprocess.run(cmd, check=True)
    return pack


def tracks(model: torch.nn.Module, periods: list, batch: int = 16) -> list[list[np.ndarray]]:
    """Per pass, per period: the direct track [rows, 4]."""
    cfg = model.cfg
    out: list[list[np.ndarray]] = []
    for s in range(0, len(periods), batch):
        part = periods[s : s + batch]
        f, mask, _ = inputs_of(part, cfg.max_rows)
        with torch.no_grad():
            ft, mt = torch.from_numpy(f), torch.from_numpy(mask)
            passes = (
                model.forward_passes(ft, mt) if cfg.passes > 1 else [model.forward_all(ft, 0, mt)]
            )
        for k, (mean, _lv, _lg) in enumerate(passes):
            if len(out) <= k:
                out.append([])
            for i, p in enumerate(part):
                t = -(-p.rows // cfg.patch_rows)
                out[k].append(direct_track(mean[i, :t].numpy(), p, cfg.patch_rows))
    return out


def medians(e: np.ndarray, period: np.ndarray, keep: np.ndarray) -> np.ndarray:
    e = np.where(np.isfinite(e), e, np.inf)
    return np.array([np.median(e[keep & (period == i)]) for i in np.unique(period[keep])])


def paired(a: np.ndarray, b: np.ndarray, seed: int = 17) -> dict[str, float]:
    d = np.log(np.clip(a, FLOOR, CEILING)) - np.log(np.clip(b, FLOOR, CEILING))
    rng = np.random.default_rng(seed)
    n = d.size
    boot = [float(np.exp(d[rng.integers(0, n, n)].mean())) for _ in range(2000)]
    lo, hi = np.quantile(boot, [0.025, 0.975])
    return {
        "ratio": float(np.exp(d.mean())),
        "lo": float(lo),
        "hi": float(hi),
        "median": float(np.exp(np.median(d))),
        "b_twice_as_bad": float(np.mean(d < -math.log(2.0))),
        "periods": int(n),
    }


def efficiency(e: np.ndarray, bound: np.ndarray, keep: np.ndarray) -> dict[str, float]:
    out = {}
    for c, name in enumerate(("range", "course", "speed")):
        ok = keep & np.isfinite(e[:, c]) & np.isfinite(bound[:, c]) & (bound[:, c] > 0)
        out[name] = float(np.median(e[ok, c] / bound[ok, c]) / Q)
    t = keep & (bound[:, 0] < 0.05)
    out["range_tight"] = float(np.median(e[t, 0] / bound[t, 0]) / Q)
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--record", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--model", action="append", default=[])
    ap.add_argument("--check", action="append", default=[])
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    torch.set_num_threads(4)

    def load(spec: str) -> tuple[str, torch.nn.Module]:
        name, rest = spec.split("=", 1)
        weights, config = rest.split(",")
        raw = json.loads(Path(config).read_text())
        return name, load_model(RegressorConfig(**raw.get("config", raw)), Path(weights))

    models = [load(s) for s in a.model]
    checks = [load(s) for s in a.check]
    res: dict[str, dict] = {}
    for split, (_ranges, count) in SPLITS.items():
        z = np.load(Path(a.record) / f"{split}.errors.npz")
        period, bound = z["period"], z["bound"].astype(np.float64)
        det = np.isfinite(bound[:, 0]) & (bound[:, 0] < UNDETERMINED)
        periods = list(iter_periods(str(generate(split, Path(a.data))), 0, count))
        truth = [truth_rows(p) for p in periods]
        owner = np.concatenate([np.full(len(range(0, p.rows, EVERY)), p.ordinal) for p in periods])
        if not np.array_equal(owner, period):
            raise SystemExit(f"{split}: the periods cut here are not the record's")
        r: dict[str, dict] = {}

        def errors(trk: list[np.ndarray], truth: list[np.ndarray] = truth) -> np.ndarray:
            return np.concatenate(
                [row_errors(t, tr)[::EVERY] for t, tr in zip(trk, truth, strict=True)]
            )

        for name, model in checks:
            e = errors(tracks(model, periods)[-1])
            ref = z[f"err_{name}"].astype(np.float64)
            both = np.isfinite(e[:, 0]) & np.isfinite(ref[:, 0])
            r[f"check/{name}"] = {
                "max_abs_difference_range": float(np.abs(e[both, 0] - ref[both, 0]).max()),
                "median_abs_difference_range": float(np.median(np.abs(e[both, 0] - ref[both, 0]))),
            }
        ctl = z[f"err_{CONTROL}"].astype(np.float64)
        mc = medians(ctl[:, 0], period, det)
        r[CONTROL] = {"efficiency": efficiency(ctl, bound, det)}
        stored = z["err_learned-s1"].astype(np.float64)
        r["learned-s1"] = {
            "control_over_model": paired(mc, medians(stored[:, 0], period, det)),
            "efficiency": efficiency(stored, bound, det),
        }
        final: dict[str, np.ndarray] = {}
        for name, model in models:
            for k, trk in enumerate(tracks(model, periods)):
                e = errors(trk)
                m = medians(e[:, 0], period, det)
                r[f"{name}/pass{k + 1}"] = {
                    "control_over_model": paired(mc, m),
                    "efficiency": efficiency(e, bound, det),
                }
                final[name] = m
        if "geo" in final and "twin" in final:
            r["twin_over_geo"] = paired(final["twin"], final["geo"])
        res[split] = r
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "summary.json").write_text(json.dumps(res, indent=1) + "\n")
    lines = ["# Spec 050 stage 1: the models' own tracks on spent seed 341", "",
             "Control ÷ model, paired per period (above 1: the model is better); efficiencies",
             "against the bound. Generated by `scripts/research/rf_stage1.py`; a development",
             "reading, not a result.", ""]  # fmt: skip
    for split, r in res.items():
        lines += [f"## {split}", "",
                  "| System | Control ÷ model | Median ratio | Model twice as bad | Periods "
                  "| Efficiency: range | tight rows | course | speed |",
                  "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]  # fmt: skip
        for name, v in r.items():
            if name.startswith("check/") or name == "twin_over_geo":
                continue
            c, e = v.get("control_over_model"), v["efficiency"]
            head = (
                f"{c['ratio']:.2f} [{c['lo']:.2f}, {c['hi']:.2f}] | {c['median']:.2f} | "
                f"{c['b_twice_as_bad']:.2f} | {c['periods']}"
                if c
                else "1 | | |"
            )
            lines.append(
                f"| `{name}` | {head} | {e['range']:.2f} | {e['range_tight']:.2f} | "
                f"{e['course']:.2f} | {e['speed']:.2f} |"
            )
        lines.append("")
        if "twin_over_geo" in r:
            t = r["twin_over_geo"]
            lines += [f"Twin ÷ refining model (last passes): {t['ratio']:.2f} "
                      f"[{t['lo']:.2f}, {t['hi']:.2f}], median {t['median']:.2f}.", ""]  # fmt: skip
        for name, v in r.items():
            if name.startswith("check/"):
                lines += [f"Check `{name[6:]}` against its stored errors (relative range): largest "
                          f"difference {v['max_abs_difference_range']:.2g}, median "
                          f"{v['median_abs_difference_range']:.2g}.", ""]  # fmt: skip
    (out / "tables.md").write_text("\n".join(lines))
    print((out / "tables.md").read_text())


if __name__ == "__main__":
    main()
