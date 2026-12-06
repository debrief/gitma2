"""Spec 051: the model's cap on the control's declaration, on fresh periods with fresh searches
(protocol ``configs/judge/protocol.json``).

``shard``: for one split (ranges, bearing-error condition) and a run of period ordinals, the
control's pipeline from nothing by ``nullscan_fresh.py`` unchanged (its elimination path, each
entry's manoeuvres invented and missed and its median range error; no truth is used by the
control), and each model's manoeuvre count at every threshold. No truth is read by a model.

``read``: the rules of ``judge_step0`` on those files, the protocol's estimands with period
bootstrap intervals, and the tables.

    python scripts/research/judge_fresh.py shard --seed 392 --ranges <f> --condition all-central \\
        --start 0 --n 40 --data <work> --model s1b=<ckpt>,<plan> --out <prefix>
    python scripts/research/judge_fresh.py read --shards <dir> --out experiments/<id>
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
from pathlib import Path
from typing import Any

import numpy as np
import torch
from judge_step0 import MAN2, QUIET, THRESHOLDS, capped, counts, pack
from nullscan_margins import ALPHAS, MARGINS, by_alpha, by_margin

from tma2.regress.model import RegressorConfig
from tma2.regress.predict import load_model
from tma2.timelate.periods import iter_periods

SPLITS = {"quiet": QUIET, "man2": MAN2}
CONDITIONS = {"off": "clean", "sigma-central": "bearing sd not told",
              "corr-central": "correlated", "all-central": "all four errors"}  # fmt: skip
PRIMARY_MODEL, PRIMARY_T, PRIMARY_CONDITION = "s1b", 0.3, "all-central"
BOOT, SEED_BOOT = 2000, 17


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
        models[name] = {str(k): {f"{t:g}": n for t, n in v.items()} for k, v in c.items()}
    Path(f"{out}.json").write_text(
        json.dumps({"split": a.split, "condition": a.condition, "seed": a.seed,
                    "start": a.start, "n": a.n, "periods": recs, "counts": models})
    )  # fmt: skip
    paths.unlink()


def _boot(n: int) -> np.ndarray:
    return np.random.default_rng(SEED_BOOT).integers(0, n, (BOOT, n))


def rate_ratio(a: np.ndarray, b: np.ndarray) -> dict[str, float]:
    """Sum of ``a`` over sum of ``b`` over the same periods (0.5 added to each), with a period
    bootstrap interval."""
    idx = _boot(a.size)
    r = (a[idx].sum(axis=1) + 0.5) / (b[idx].sum(axis=1) + 0.5)
    lo, hi = np.quantile(r, [0.025, 0.975])
    return {"ratio": float((a.sum() + 0.5) / (b.sum() + 0.5)), "lo": float(lo), "hi": float(hi),
            "a": float(a.sum()), "b": float(b.sum()), "periods": int(a.size)}  # fmt: skip


def paired_ratio(a: np.ndarray, b: np.ndarray) -> dict[str, float]:
    """Geometric mean of a ÷ b per period (above 1: b is better), with what goes beside it."""
    d = np.log(np.clip(a, 1e-4, 1e2)) - np.log(np.clip(b, 1e-4, 1e2))
    m = d[_boot(d.size)].mean(axis=1)
    lo, hi = np.quantile(m, [0.025, 0.975])
    k = int(0.1 * d.size)
    trim = np.sort(d)[k : d.size - k]
    return {"ratio": float(np.exp(d.mean())), "lo": float(np.exp(lo)), "hi": float(np.exp(hi)),
            "median_unit_ratio": float(np.exp(np.median(d))),
            "share_better": float(np.mean(d > 0)), "share_worse": float(np.mean(d < 0)),
            "share_2x_better": float(np.mean(d > math.log(2))),
            "share_2x_worse": float(np.mean(d < -math.log(2))),
            "trim_both": float(np.exp(trim.mean())), "unit_count": int(d.size),
            "sd_log_unit": float(d.std())}  # fmt: skip


def read(a: argparse.Namespace) -> None:
    data: dict[tuple[str, str], list[dict]] = {}
    cnt: dict[tuple[str, str], dict[str, dict[str, dict[str, int]]]] = {}
    for f in sorted(Path(a.shards).glob("*.json")):
        if f.name in ("run.json", "ci.json"):
            continue
        z = json.loads(f.read_text())
        key = (z["split"], z["condition"])
        data.setdefault(key, []).extend(z["periods"])
        for mn, c in z["counts"].items():
            cnt.setdefault(key, {}).setdefault(mn, {}).update(c)
    res: dict[str, Any] = {}
    lines = ["# Spec 051: the model's cap on the control's declaration, fresh periods", "",
             "Generated by `scripts/research/judge_fresh.py read`.", ""]  # fmt: skip
    for cond, label in CONDITIONS.items():
        q, m = data.get(("quiet", cond), []), data.get(("man2", cond), [])
        if not q:
            continue
        cq, cm = cnt[("quiet", cond)], cnt.get(("man2", cond), {})
        rows: list[dict[str, Any]] = []

        def pick_cap(r: dict, c: dict, mn: str, th: float) -> dict:
            return capped(r, c[mn][str(r["ordinal"])][f"{th:g}"])

        def add(label: str, pq, pm, rows=rows, q=q, m=m) -> None:  # type: ignore[no-untyped-def]
            rows.append({
                "rule": label,
                "quiet_false": sum(pq(r)["manoeuvres"] > 0 for r in q) / len(q),
                "invented": sum(pm(r)["invented"] for r in m) if m else None,
                "missed": sum(pm(r)["missed"] for r in m) if m else None,
            })  # fmt: skip

        for g in MARGINS:
            add(f"control, margin {g:g}", lambda r, g=g: by_margin(r, g),
                lambda r, g=g: by_margin(r, g))  # fmt: skip
        for al in ALPHAS:
            add(f"null rule, level {al:g}", lambda r, al=al: by_alpha(r, al),
                lambda r, al=al: by_alpha(r, al))  # fmt: skip
        for mn in cq:
            for th in THRESHOLDS:
                add(f"{mn}, cap at {th:g}",
                    lambda r, mn=mn, th=th, cq=cq: pick_cap(r, cq, mn, th),
                    lambda r, mn=mn, th=th, cm=cm: pick_cap(r, cm, mn, th))  # fmt: skip
        out: dict[str, Any] = {"rows": rows, "quiet_periods": len(q), "man2_periods": len(m),
                               "true_manoeuvres": sum(r["true"] for r in m)}  # fmt: skip
        if m and PRIMARY_MODEL in cq:
            est: dict[str, Any] = {}
            for th in (PRIMARY_T, 0.5):
                capm = [pick_cap(r, cm, PRIMARY_MODEL, th) for r in m]
                capq = [pick_cap(r, cq, PRIMARY_MODEL, th) for r in q]
                missed = sum(x["missed"] for x in capm)
                ok = [g for g in MARGINS if sum(by_margin(r, g)["missed"] for r in m) >= missed]
                g = min(ok) if ok else max(MARGINS)
                e = {
                    "matched_margin": g,
                    "missed_cap": missed,
                    "missed_control_matched": sum(by_margin(r, g)["missed"] for r in m),
                    "missed_control_margin1": sum(by_margin(r, 1.0)["missed"] for r in m),
                    "E1_quiet_false_control_over_cap": rate_ratio(
                        np.array([by_margin(r, g)["manoeuvres"] > 0 for r in q], dtype=float),
                        np.array([x["manoeuvres"] > 0 for x in capq], dtype=float),
                    ),
                    "E1_at_margin1": rate_ratio(
                        np.array([by_margin(r, 1.0)["manoeuvres"] > 0 for r in q], dtype=float),
                        np.array([x["manoeuvres"] > 0 for x in capq], dtype=float),
                    ),
                    "E2_invented_control_over_cap": rate_ratio(
                        np.array([by_margin(r, g)["invented"] for r in m], dtype=float),
                        np.array([x["invented"] for x in capm], dtype=float),
                    ),
                    "C1_range_control_margin1_over_cap": paired_ratio(
                        np.array([by_margin(r, 1.0)["abs_log_range"] for r in m]),
                        np.array([x["abs_log_range"] for x in capm]),
                    ),
                    "C1_range_control_matched_over_cap": paired_ratio(
                        np.array([by_margin(r, g)["abs_log_range"] for r in m]),
                        np.array([x["abs_log_range"] for x in capm]),
                    ),
                }
                est[f"cap-{th:g}"] = e
            out["estimands"] = est
        res[cond] = out
        lines += [f"## {label} ({len(q)} quiet periods, {len(m)} Annex B periods, "
                  f"{out['true_manoeuvres']} manoeuvres)", "",
                  "| Rule | Quiet periods given a manoeuvre | Invented | Missed |",
                  "| --- | --- | --- | --- |"]  # fmt: skip
        for r in rows:
            i = lambda v: "-" if v is None else str(v)  # noqa: E731
            lines.append(
                f"| {r['rule']} | {r['quiet_false']:.3f} | {i(r['invented'])} | {i(r['missed'])} |"
            )
        lines.append("")
        for name, e in out.get("estimands", {}).items():
            f3 = lambda c: f"{c['ratio']:.3f} [{c['lo']:.3f}, {c['hi']:.3f}]"  # noqa: E731
            c1 = e["C1_range_control_margin1_over_cap"]
            lines += [
                f"`{PRIMARY_MODEL}` {name}: missed {e['missed_cap']} (control at margin 1 "
                f"{e['missed_control_margin1']}); matched control margin "
                f"{e['matched_margin']:g} (missed {e['missed_control_matched']}).", "",
                f"- E1, quiet periods given a manoeuvre, control (matched) ÷ cap: "
                f"{f3(e['E1_quiet_false_control_over_cap'])}; control at margin 1 ÷ cap: "
                f"{f3(e['E1_at_margin1'])}",
                f"- E2, manoeuvres invented, control (matched) ÷ cap: "
                f"{f3(e['E2_invented_control_over_cap'])}",
                f"- C1, range error per period, control at margin 1 ÷ cap: {f3(c1)}; median "
                f"{c1['median_unit_ratio']:.2f}; better {c1['share_better']:.2f}, worse "
                f"{c1['share_worse']:.2f}, twice as good {c1['share_2x_better']:.2f}, twice as "
                f"bad {c1['share_2x_worse']:.2f}; trimmed both ends {c1['trim_both']:.3f}; "
                f"{c1['unit_count']} periods; against the matched margin: "
                f"{f3(e['C1_range_control_matched_over_cap'])}", "",
            ]  # fmt: skip
    outd = Path(a.out)
    outd.mkdir(parents=True, exist_ok=True)
    (outd / "summary.json").write_text(json.dumps(res, indent=1) + "\n")
    (outd / "tables.md").write_text("\n".join(lines))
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
    s.set_defaults(fn=shard)
    r = sub.add_parser("read")
    r.add_argument("--shards", required=True)
    r.add_argument("--out", required=True)
    r.set_defaults(fn=read)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
