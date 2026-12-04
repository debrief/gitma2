"""Classical read-outs of the refining model (spec 050, protocol ``configs/rf/readout.json``):
one shard of periods of spent seed 341. A development reading; no truth is read by a read-out.

For each period the model (its last pass) gives a track and a manoeuvre probability per token.
On the bearings the control sees (wild ones edited out, the effective sd where a correlation is
estimated: ``timelate.carry.solve_ctl``'s first lines), under the control's priors and settings
(``configs/timelate/tl-e.json``):

- ``own``: the model's own track (what stage 1b scored);
- ``arc-pT``: spec 016's read-out, the arc model with Annex B's prior fitted at the manoeuvres
  read from the probability at threshold T, started from the model's track; the model's own
  track where the fit fails or is not acceptable (``run3.refit_acceptable``);
- ``start``: the control's evidence search under Annex B's and the broadened prior, pooled and
  declared at margin 1 with quiet probability 0.01, with one start in place of the control's
  two: the arc fit at the model's manoeuvres (threshold 0.5) from the model's track. The
  evidence adds, removes and re-kinds manoeuvres as it does for the control.

Writes ``<out>.npz`` (``period``, ``err_<system>`` at every sixth row, as the record's rows)
and ``<out>.json`` (seconds, spans and fall-backs per period).

    python scripts/research/rf_readout.py shard --data <work> --split shift --start 0 \\
        --count 12 --weights <ckpt> --config configs/regress/rf-s1b-geo.json --out <prefix>
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Any

import numpy as np
import torch
from rf_stage1 import CONTROL, EVERY, SPLITS, UNDETERMINED, generate, medians, paired, reading

from tma2.regress.model import RegressorConfig
from tma2.regress.period_data import inputs_of
from tma2.regress.predict import load_model
from tma2.timelate.arc import solve_arc
from tma2.timelate.carry import MARGIN, QUIET
from tma2.timelate.corr import MIN_SHARE, edited, effective, estimate
from tma2.timelate.hedge import declared, elimination_path, pool
from tma2.timelate.learned import arc_readout, direct_track, spans_from_logit, token_times
from tma2.timelate.periods import iter_periods
from tma2.timelate.prior import ManoeuvrePrior
from tma2.timelate.retest import Problem
from tma2.timelate.run3 import refit_acceptable
from tma2.timelate.score import row_errors, truth_rows
from tma2.timelate.search import candidate_set, evidence_search

PLAN = "configs/timelate/tl-e.json"
THRESHOLDS = (0.3, 0.5, 0.7)
START_THRESHOLD = 0.5


def model_outputs(model: torch.nn.Module, periods: list) -> list[tuple[np.ndarray, np.ndarray]]:
    """Per period: the last pass's direct track [rows, 4] and manoeuvre probability [tokens]."""
    cfg = model.cfg
    out = []
    for s in range(0, len(periods), 16):
        part = periods[s : s + 16]
        f, mask, _ = inputs_of(part, cfg.max_rows)
        with torch.no_grad():
            ft, mt = torch.from_numpy(f), torch.from_numpy(mask)
            mean, _lv, logit = (
                model.forward_passes(ft, mt)[-1] if cfg.passes > 1 else model.forward_all(ft, 0, mt)
            )
        for i, p in enumerate(part):
            t = -(-p.rows // cfg.patch_rows)
            prob = 1.0 / (1.0 + np.exp(-logit[i, :t].numpy().astype(np.float64)))
            out.append((direct_track(mean[i, :t].numpy(), p, cfg.patch_rows), prob))
    return out


def started_search(
    px: Problem, priors: dict[str, Any], direct: np.ndarray, spans: np.ndarray, s: dict[str, Any]
) -> tuple[np.ndarray, np.ndarray] | None:
    """``start``: declared track and spans, or None when no candidate has a finite evidence."""
    t, ox, oy, z, v, sigma = px
    f0, _, _ = solve_arc(t, ox, oy, z, v, sigma, spans, direct)
    top = int(s["candidates"])
    sets = []
    for key in ("v3", "broad"):
        seen = evidence_search(
            px, f0.theta, spans, priors[key], int(s["max_manoeuvres"]), int(s["steps"])
        )[1]
        sets.append([(h, f"m/{key}") for h, _p in candidate_set(seen, top=top)])
    cands = pool(sets, top)
    if not cands:
        return None
    h0, tag0 = cands[0]
    path = elimination_path(px, h0, priors[tag0.split("/")[1]])
    h = path[declared(path, MARGIN, QUIET)]
    return h.fit.states, h.fit.spans


def shard(a: argparse.Namespace) -> None:
    torch.set_num_threads(1)
    plan = json.loads(Path(PLAN).read_text())
    priors = {
        "v3": ManoeuvrePrior.from_ranges(json.loads(Path(plan["prior"]).read_text()), 3),
        "broad": ManoeuvrePrior.from_ranges(json.loads(Path(plan["prior_broad"]).read_text()), 3),
    }
    raw = json.loads(Path(a.config).read_text())
    model = load_model(RegressorConfig(**raw.get("config", raw)), Path(a.weights))
    pack = generate(a.split, Path(a.data))
    periods = list(iter_periods(str(pack), a.start, a.count))
    names = ["own", *(f"arc-p{t:g}" for t in THRESHOLDS), "start"]
    errs: dict[str, list[np.ndarray]] = {n: [] for n in names}
    owner, recs = [], []
    for x, (direct, prob) in zip(periods, model_outputs(model, periods), strict=True):
        lo, hi = x.first, x.first + x.rows
        t = x.own[lo:hi, 0].astype(np.float64) - float(x.own[lo, 0])
        ox, oy = x.own[lo:hi, 1].astype(np.float64), x.own[lo:hi, 2].astype(np.float64)
        z, v = x.obs[lo:hi, 1].astype(np.float64), x.obs[lo:hi, 2] != 0
        pb: Problem = (t, ox, oy, z, v, float(x.meta["parameters"]["noise_sigma_rad"]))
        pe, _n = edited(pb)
        share, tau = estimate(pe)
        px = effective(pe, share, tau) if share >= MIN_SHARE else pe
        tok = token_times(x.rows, float(t[1] - t[0]), model.cfg.patch_rows)
        direct = direct.astype(np.float64)
        tracks: dict[str, np.ndarray] = {"own": direct}
        rec: dict[str, Any] = {"ordinal": int(x.ordinal), "seconds": {}, "spans": {}, "fell": []}
        for th in THRESHOLDS:
            n = f"arc-p{th:g}"
            spans = spans_from_logit(prob, tok, threshold=th)
            rec["spans"][n] = spans.tolist()
            t1 = time.perf_counter()
            try:
                fit, _k, _e = arc_readout(px, direct, spans, priors["v3"])
                if not refit_acceptable(px, fit, direct, priors["v3"]):
                    raise ValueError("not acceptable")
                tracks[n] = fit.states
            except ValueError:
                tracks[n] = direct
                rec["fell"].append(n)
            rec["seconds"][n] = round(time.perf_counter() - t1, 2)
        t1 = time.perf_counter()
        got = None
        try:
            got = started_search(
                px, priors, direct, spans_from_logit(prob, tok, START_THRESHOLD), plan["settings"]
            )
        except ValueError:
            pass
        if got is None or not np.isfinite(got[0]).all():
            tracks["start"] = direct
            rec["fell"].append("start")
        else:
            tracks["start"] = got[0]
            rec["spans"]["start"] = got[1].tolist()
        rec["seconds"]["start"] = round(time.perf_counter() - t1, 2)
        tr = truth_rows(x)
        for n in names:
            errs[n].append(row_errors(tracks[n], tr)[::EVERY].astype(np.float32))
        owner.append(np.full(len(range(0, x.rows, EVERY)), x.ordinal, dtype=np.int64))
        recs.append(rec)
        print(json.dumps(rec["seconds"]), rec["fell"], flush=True)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        f"{out}.npz",
        period=np.concatenate(owner),
        **{f"err_{n}": np.concatenate(e) for n, e in errs.items()},
    )
    Path(f"{out}.json").write_text(
        json.dumps({"split": a.split, "start": a.start, "count": a.count, "periods": recs}) + "\n"
    )


def read(a: argparse.Namespace) -> None:
    """Merge the shards in ``--shards`` and read every system against the record's control and
    against the model's own track."""
    res: dict[str, Any] = {}
    for split in SPLITS:
        files = sorted(Path(a.shards).glob(f"{split}.*.npz"))
        if not files:
            continue
        parts = [np.load(f) for f in files]
        z = np.load(Path(a.record) / f"{split}.errors.npz")
        period, bound = z["period"], z["bound"].astype(np.float64)
        got = np.concatenate([q["period"] for q in parts])
        if not np.array_equal(got, period):
            raise SystemExit(f"{split}: the shards' periods are not the record's")
        det = np.isfinite(bound[:, 0]) & (bound[:, 0] < UNDETERMINED)
        ctl = z[f"err_{CONTROL}"].astype(np.float64)
        metas = [
            m for f in files for m in json.loads(f.with_suffix(".json").read_text())["periods"]
        ]
        names = [k[4:] for k in parts[0].files if k.startswith("err_")]
        errs = {n: np.concatenate([q[f"err_{n}"] for q in parts]).astype(np.float64) for n in names}
        r: dict[str, Any] = {}
        for n in names:
            v = reading(errs[n], ctl, period, bound, det)
            if n != "own":
                for c, q in enumerate(("range", "course", "speed")):
                    v[f"own_over_system_{q}"] = paired(
                        medians(errs["own"][:, c], period, det), medians(errs[n][:, c], period, det)
                    )
                v["fell_back"] = float(np.mean([n in m["fell"] for m in metas]))
                v["seconds_median"] = float(np.median([m["seconds"][n] for m in metas]))
            r[n] = v
        res[split] = r
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "summary.json").write_text(json.dumps(res, indent=1) + "\n")

    def f(c: dict[str, float], digits: int = 2) -> str:
        return f"{c['ratio']:.{digits}f} [{c['lo']:.{digits}f}, {c['hi']:.{digits}f}]"

    lines = ["# Spec 050: classical read-outs of the stage 1b model", "",
             "Control ÷ system, paired per period (above 1: the system is better), and the model's",
             "own track ÷ system. Generated by `scripts/research/rf_readout.py read`; a development",
             "reading on spent seed 341, not a result.", ""]  # fmt: skip
    for split, r in res.items():
        lines += [f"## {split}", "",
                  "| System | Range | Median | Twice as bad | Periods | Course | Speed "
                  "| Tight third | Middle | Loose third | Own ÷ system: range | course | speed "
                  "| Fell back | Seconds |",
                  "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- "
                  "| --- | --- |"]  # fmt: skip
        for n, v in r.items():
            c = v["control_over_model"]
            row = (
                f"| `{n}` | {f(c)} | {c['median']:.2f} | {c['b_twice_as_bad']:.2f} "
                f"| {c['periods']} | {f(v['control_over_model_course'])} "
                f"| {f(v['control_over_model_speed'])} | "
                + " | ".join(f"{x['ratio']:.2f}" for x in v["thirds"])
            )
            if n == "own":
                row += " | | | | | |"
            else:
                row += (
                    f" | {f(v['own_over_system_range'])} | {f(v['own_over_system_course'])} "
                    f"| {f(v['own_over_system_speed'])} | {v['fell_back']:.2f} "
                    f"| {v['seconds_median']:.1f} |"
                )
            lines.append(row)
        lines.append("")
    (out / "tables.md").write_text("\n".join(lines))
    print("\n".join(lines))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("shard")
    s.add_argument("--data", required=True)
    s.add_argument("--split", required=True, choices=list(SPLITS))
    s.add_argument("--start", type=int, required=True)
    s.add_argument("--count", type=int, required=True)
    s.add_argument("--weights", required=True)
    s.add_argument("--config", required=True)
    s.add_argument("--out", required=True)
    s.set_defaults(fn=shard)
    r = sub.add_parser("read")
    r.add_argument("--shards", required=True)
    r.add_argument("--record", required=True)
    r.add_argument("--out", required=True)
    r.set_defaults(fn=read)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
