"""Spec 051, the trained judge (``configs/judge/protocol-2.json``): fresh periods, the standing
control's fresh searches and each model's count of manoeuvre runs at a finer grid of thresholds;
the choice of each model's threshold on validation periods; the registered rule on test periods.

``shard`` is ``judge_fresh.py shard`` (unchanged, the control's paths by ``nullscan_fresh.py``)
with the thresholds of this file. ``validate`` chooses, per model, the highest threshold whose
cost C1 (range error, control at margin 1 ÷ cap) has its lower limit at or above the line under
every condition with manoeuvring periods (the lowest threshold if none does). ``test`` reads
each model at its chosen threshold against the control at matched misses (its margin curve and
note 16's null rule) and applies the rule; every threshold is tabled beside.

    python scripts/research/judge2.py shard --seed S --split quiet --condition off --start 0 \
        --n 10 --data <work> --model ft=<weights>,<plan> --out <prefix>
    python scripts/research/judge2.py validate --shards <dir> --out <dir>
    python scripts/research/judge2.py test --shards <dir> --chosen <chosen.json> --out <dir>
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import numpy as np
import torch
from judge_fresh import CONDITIONS, SPLITS, paired_ratio, rate_ratio
from judge_step0 import capped, model_outputs, pack, token_times
from nullscan_margins import ALPHAS, MARGINS, by_alpha, by_margin

from tma2.regress.model import RegressorConfig
from tma2.regress.predict import load_model
from tma2.timelate.learned import spans_from_logit
from tma2.timelate.periods import iter_periods

THRESHOLDS = (0.02, 0.05, 0.1, 0.15, 0.2, 0.3, 0.5, 0.7, 0.9)
LINE = 0.95
TRAINED, UNTRAINED, PRIMARY = "ft", "s1b", "all-central"


def counts(model: torch.nn.Module, periods: list) -> dict[int, dict[str, int]]:  # type: ignore[type-arg]
    """Per period ordinal: runs of the manoeuvre probability above each threshold."""
    out: dict[int, dict[str, int]] = {}
    for p, (_trk, prob) in zip(periods, model_outputs(model, periods), strict=True):
        dt = float(p.own[p.first + 1, 0] - p.own[p.first, 0])
        tok = token_times(p.rows, dt, model.cfg.patch_rows)
        out[p.ordinal] = {
            f"{th:g}": int(spans_from_logit(prob, tok, threshold=th).shape[0]) for th in THRESHOLDS
        }
    return out


def shard(a: argparse.Namespace) -> None:
    torch.set_num_threads(1)
    cond = None if a.condition == "off" else a.condition
    pk = pack(Path(a.data), SPLITS[a.split], cond, a.count, a.seed)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    paths = Path(f"{out}.paths.json")
    here = Path(__file__).parent
    subprocess.run(
        [sys.executable, str(here / "nullscan_fresh.py"), str(pk), str(a.start), str(a.n),
         str(paths)],
        check=True,
    )  # fmt: skip
    recs = json.loads(paths.read_text())
    periods = list(iter_periods(str(pk), a.start, a.n))
    models: dict[str, Any] = {}
    for spec in a.model:
        name, rest = spec.split("=", 1)
        weights, config = rest.split(",")
        raw = json.loads(Path(config).read_text())
        c = counts(load_model(RegressorConfig(**raw.get("config", raw)), Path(weights)), periods)
        models[name] = {str(k): v for k, v in c.items()}
    Path(f"{out}.json").write_text(
        json.dumps({"split": a.split, "condition": a.condition, "seed": a.seed,
                    "start": a.start, "n": a.n, "periods": recs, "counts": models})
    )  # fmt: skip
    paths.unlink()


def load(shards: str) -> tuple[dict, dict]:  # type: ignore[type-arg]
    data: dict[tuple[str, str], list[dict]] = {}  # type: ignore[type-arg]
    cnt: dict[tuple[str, str], dict[str, dict[str, dict[str, int]]]] = {}
    for f in sorted(Path(shards).glob("*.json")):
        if f.name in ("run.json", "ci.json"):
            continue
        z = json.loads(f.read_text())
        key = (z["split"], z["condition"])
        data.setdefault(key, []).extend(z["periods"])
        for mn, c in z["counts"].items():
            cnt.setdefault(key, {}).setdefault(mn, {}).update(c)
    return data, cnt


def _false(rows: list[dict]) -> np.ndarray:  # type: ignore[type-arg]
    return np.array([x["manoeuvres"] > 0 for x in rows], dtype=float)


def _col(rows: list[dict], key: str) -> np.ndarray:  # type: ignore[type-arg]
    return np.array([x[key] for x in rows], dtype=float)


def caps(data: dict, cnt: dict, cond: str, model: str, th: float) -> tuple[list, list]:  # type: ignore[type-arg]
    """(quiet, Annex B) declared path entries of the model's cap at a threshold."""
    out = []
    for split in ("quiet", "man2"):
        rows = data.get((split, cond), [])
        c = cnt.get((split, cond), {}).get(model, {})
        out.append([capped(r, c[str(r["ordinal"])][f"{th:g}"]) for r in rows])
    return out[0], out[1]


def measure(data: dict, cnt: dict, cond: str, model: str, th: float) -> dict[str, Any]:  # type: ignore[type-arg]
    q, m = data[("quiet", cond)], data.get(("man2", cond), [])
    capq, capm = caps(data, cnt, cond, model, th)
    e: dict[str, Any] = {
        "quiet_false": float(_false(capq).mean()),
        "E1_at_margin1": rate_ratio(_false([by_margin(r, 1.0) for r in q]), _false(capq)),
    }
    if not m:
        return e
    missed = sum(x["missed"] for x in capm)
    ok = [g for g in MARGINS if sum(by_margin(r, g)["missed"] for r in m) >= missed]
    g = min(ok) if ok else max(MARGINS)
    oka = [al for al in ALPHAS if sum(by_alpha(r, al)["missed"] for r in m) >= missed]
    al = max(oka) if oka else min(ALPHAS)
    mq, mm_ = [by_margin(r, g) for r in q], [by_margin(r, g) for r in m]
    nq, nm = [by_alpha(r, al) for r in q], [by_alpha(r, al) for r in m]
    one = [by_margin(r, 1.0) for r in m]
    e.update(
        invented=sum(x["invented"] for x in capm),
        missed=missed,
        missed_margin1=sum(x["missed"] for x in one),
        matched_margin=g,
        missed_matched=sum(x["missed"] for x in mm_),
        matched_alpha=al,
        missed_null=sum(x["missed"] for x in nm),
        E1=rate_ratio(_false(mq), _false(capq)),
        E2=rate_ratio(_col(mm_, "invented"), _col(capm, "invented")),
        E1_null=rate_ratio(_false(nq), _false(capq)),
        E2_null=rate_ratio(_col(nm, "invented"), _col(capm, "invented")),
        C1=paired_ratio(_col(one, "abs_log_range"), _col(capm, "abs_log_range")),
        C1_matched=paired_ratio(_col(mm_, "abs_log_range"), _col(capm, "abs_log_range")),
    )
    return e


def curve(data: dict, cnt: dict) -> dict[str, Any]:  # type: ignore[type-arg]
    res: dict[str, Any] = {}
    for cond in CONDITIONS:
        q, m = data.get(("quiet", cond), []), data.get(("man2", cond), [])
        if not q:
            continue
        ctl = {}
        for label, pick, args in (("margin", by_margin, MARGINS), ("null level", by_alpha, ALPHAS)):
            for x in args:
                ctl[f"{label} {x:g}"] = {
                    "quiet_false": float(_false([pick(r, x) for r in q]).mean()),
                    "invented": sum(pick(r, x)["invented"] for r in m) if m else None,
                    "missed": sum(pick(r, x)["missed"] for r in m) if m else None,
                }
        res[cond] = {
            "quiet_periods": len(q),
            "man2_periods": len(m),
            "true_manoeuvres": sum(r["true"] for r in m),
            "control": ctl,
            "models": {
                mn: {f"{th:g}": measure(data, cnt, cond, mn, th) for th in THRESHOLDS}
                for mn in cnt[("quiet", cond)]
            },
        }
    return res


def choose(res: dict[str, Any], model: str, line: float = LINE) -> dict[str, Any]:
    ok = [
        th for th in THRESHOLDS
        if all("C1" not in c["models"][model][f"{th:g}"]
               or c["models"][model][f"{th:g}"]["C1"]["lo"] >= line for c in res.values())
    ]  # fmt: skip
    return {"threshold": max(ok) if ok else min(THRESHOLDS), "passed_line": bool(ok)}


def _f3(c: dict[str, float]) -> str:
    return f"{c['ratio']:.3f} [{c['lo']:.3f}, {c['hi']:.3f}]"


def tables(res: dict[str, Any], title: str) -> list[str]:
    lines = [f"# {title}", "", "Generated by `scripts/research/judge2.py`.", ""]
    for cond, out in res.items():
        lines += [f"## {CONDITIONS[cond]} ({out['quiet_periods']} quiet periods, "
                  f"{out['man2_periods']} Annex B periods, {out['true_manoeuvres']} manoeuvres)",
                  "",
                  "| Rule | Quiet periods given a manoeuvre | Invented | Missed | Matched margin "
                  "| E1 | E2 | Null level | E1 (null rule) | E2 (null rule) "
                  "| C1 (against margin 1) | median | twice as bad | C1 (matched) |",
                  "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- "
                  "| --- |"]  # fmt: skip
        d = lambda v: "-" if v is None else str(v)  # noqa: E731
        for g, c in out["control"].items():
            lines.append(f"| control, {g} | {c['quiet_false']:.3f} | {d(c['invented'])} | "
                         f"{d(c['missed'])} | | | | | | | | | | |")  # fmt: skip
        for mn, rows in out["models"].items():
            for th, e in rows.items():
                if "C1" in e:
                    lines.append(
                        f"| {mn}, cap at {th} | {e['quiet_false']:.3f} | {e['invented']} | "
                        f"{e['missed']} | {e['matched_margin']:g} | {_f3(e['E1'])} | "
                        f"{_f3(e['E2'])} | {e['matched_alpha']:g} | {_f3(e['E1_null'])} | "
                        f"{_f3(e['E2_null'])} | {_f3(e['C1'])} | "
                        f"{e['C1']['median_unit_ratio']:.2f} | {e['C1']['share_2x_worse']:.2f} | "
                        f"{_f3(e['C1_matched'])} |"
                    )
                else:
                    lines.append(f"| {mn}, cap at {th} | {e['quiet_false']:.3f} | - | - | | "
                                 f"{_f3(e['E1_at_margin1'])} (margin 1) | | | | | | | | |")  # fmt: skip
        lines.append("")
    return lines


def verdict(res: dict[str, Any], model: str, th: float, line: float = LINE) -> dict[str, Any]:
    """The registered rule for one model at one threshold."""
    key = f"{th:g}"
    p = res[PRIMARY]["models"][model][key]
    gains = {k: p[k]["lo"] > 1.0 for k in ("E1", "E2", "E1_null", "E2_null")}
    cost = {c: o["models"][model][key]["C1"]["lo"] > line
            for c, o in res.items() if "C1" in o["models"][model][key]}  # fmt: skip
    harm = {c: o["models"][model][key]["C1_matched"]["hi"] < 1.0
            for c, o in res.items() if "C1_matched" in o["models"][model][key]}  # fmt: skip
    if any(harm.values()):
        out = "harm"
    elif all(gains.values()) and all(cost.values()):
        out = "holds"
    else:
        out = "not shown"
    return {"threshold": th, "gains": gains, "cost_line_passed": cost, "harm": harm,
            "outcome": out}  # fmt: skip


def validate(a: argparse.Namespace) -> None:
    data, cnt = load(a.shards)
    res = curve(data, cnt)
    models = sorted({mn for o in res.values() for mn in o["models"]})
    chosen = {mn: choose(res, mn) for mn in models}
    outd = Path(a.out)
    outd.mkdir(parents=True, exist_ok=True)
    (outd / "chosen.json").write_text(json.dumps({"line": LINE, "chosen": chosen}, indent=1) + "\n")
    (outd / "summary.json").write_text(json.dumps(res, indent=1) + "\n")
    lines = tables(res, "Spec 051, the trained judge: validation periods (threshold choice)")
    lines += ["## Threshold by the rule", ""]
    for mn, c in chosen.items():
        lines.append(f"- `{mn}`: {c['threshold']:g}" + ("" if c["passed_line"] else
                     " (no threshold passed the line: the lowest of the grid)"))  # fmt: skip
    (outd / "tables.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


def test(a: argparse.Namespace) -> None:
    data, cnt = load(a.shards)
    res = curve(data, cnt)
    chosen = json.loads(Path(a.chosen).read_text())["chosen"]
    out: dict[str, Any] = {"chosen": chosen, "verdicts": {}, "direct": {}}
    for mn, c in chosen.items():
        if all(mn in o["models"] for o in res.values()):
            out["verdicts"][mn] = verdict(res, mn, float(c["threshold"]))
    if TRAINED in out["verdicts"] and UNTRAINED in out["verdicts"]:
        ta, tb = (float(chosen[k]["threshold"]) for k in (TRAINED, UNTRAINED))
        for cond in res:
            qa, ma = caps(data, cnt, cond, TRAINED, ta)
            qb, mb = caps(data, cnt, cond, UNTRAINED, tb)
            d: dict[str, Any] = {"quiet_false_untrained_over_trained":
                                 rate_ratio(_false(qb), _false(qa))}  # fmt: skip
            if ma:
                d.update(
                    invented_untrained_over_trained=rate_ratio(
                        _col(mb, "invented"), _col(ma, "invented")),
                    missed_trained=sum(x["missed"] for x in ma),
                    missed_untrained=sum(x["missed"] for x in mb),
                    range_untrained_over_trained=paired_ratio(
                        _col(mb, "abs_log_range"), _col(ma, "abs_log_range")),
                )  # fmt: skip
            out["direct"][cond] = d
        va, vb = out["verdicts"][TRAINED], out["verdicts"][UNTRAINED]
        p = out["direct"][PRIMARY]
        better = (
            p["invented_untrained_over_trained"]["lo"] > 1.0
            and p["missed_trained"] <= p["missed_untrained"]
            and not any(d["range_untrained_over_trained"]["hi"] < 1.0
                        for d in out["direct"].values() if "range_untrained_over_trained" in d)
        )  # fmt: skip
        out["training_shown"] = bool(
            va["outcome"] == "holds" and (vb["outcome"] != "holds" or better)
        )
    out["conditions"] = res
    outd = Path(a.out)
    outd.mkdir(parents=True, exist_ok=True)
    (outd / "summary.json").write_text(json.dumps(out, indent=1) + "\n")
    lines = tables(res, "Spec 051, the trained judge: test periods")
    lines += ["## The rule", ""]
    for mn, v in out["verdicts"].items():
        lines.append(f"- `{mn}` at {v['threshold']:g}: **{v['outcome']}** (gains {v['gains']}; "
                     f"cost line passed {v['cost_line_passed']}; harm {v['harm']})")  # fmt: skip
    if "training_shown" in out:
        lines += ["", f"Training shown: **{out['training_shown']}**", "",
                  "| Condition | Quiet false, untrained ÷ trained | Invented, untrained ÷ trained "
                  "| Missed (trained, untrained) | Range error, untrained ÷ trained |",
                  "| --- | --- | --- | --- | --- |"]  # fmt: skip
        for cond, d in out["direct"].items():
            if "missed_trained" in d:
                lines.append(
                    f"| {CONDITIONS[cond]} | {_f3(d['quiet_false_untrained_over_trained'])} | "
                    f"{_f3(d['invented_untrained_over_trained'])} | {d['missed_trained']}, "
                    f"{d['missed_untrained']} | {_f3(d['range_untrained_over_trained'])} |"
                )
            else:
                lines.append(f"| {CONDITIONS[cond]} | "
                             f"{_f3(d['quiet_false_untrained_over_trained'])} | - | - | - |")  # fmt: skip
    (outd / "tables.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("shard")
    s.add_argument("--seed", type=int, required=True)
    s.add_argument("--count", type=int, default=1350)
    s.add_argument("--split", required=True, choices=list(SPLITS))
    s.add_argument("--condition", required=True, choices=list(CONDITIONS))
    s.add_argument("--start", type=int, required=True)
    s.add_argument("--n", type=int, required=True)
    s.add_argument("--data", required=True)
    s.add_argument("--model", action="append", required=True)
    s.add_argument("--out", required=True)
    v = sub.add_parser("validate")
    v.add_argument("--shards", required=True)
    v.add_argument("--out", required=True)
    t = sub.add_parser("test")
    t.add_argument("--shards", required=True)
    t.add_argument("--chosen", required=True)
    t.add_argument("--out", required=True)
    a = ap.parse_args()
    {"shard": shard, "validate": validate, "test": test}[a.cmd](a)


if __name__ == "__main__":
    main()
