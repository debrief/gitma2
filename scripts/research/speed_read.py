"""Read ``speed_dev.py``'s shards: each speed hint as a system beside bearings only.

Per split and treatment: the fit told the true turns and the display's splitter (network's
fits in the pool, weight 0.2, fewest turns within a score of 1), median errors, turns found
and invented at 120 s, periods given a turn; then paired ratios bearings only ÷ hint, overall
and by whether the period holds an ownship turn.

    python scripts/research/speed_read.py --shards <dir> --out experiments/<id> [--plan <plan>]
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

import numpy as np
import split_read as sr

WEIGHT, MARGIN = 0.2, 1.0
ORDER = ("none", "s05", "s05r", "s10", "s20", "s40", "s10r", "bad")
TITLE = {"none": "bearings only", "s05": "speed to 5%", "s10": "speed to 10%",
         "s20": "speed to 20%", "s40": "speed to 40%",
         "s10r": "speed to 10% and its change to 2%",
         "s05r": "speed to 5% and its change to 2%", "bad": "30% out, stated 10%"}  # fmt: skip
BOOT, SEED_BOOT = 2000, 17


def best(hs: list[dict[str, Any]], prob: np.ndarray) -> dict[str, Any]:
    """``split_fresh.best`` at the display's setting."""
    fin = [h for h in hs if np.isfinite(h["evq"])]
    sc = [h["evq"] + WEIGHT * sr.token_loglik(prob, h["spans"]) for h in fin]
    i = int(np.argmax(sc))
    near = [j for j in range(len(fin)) if sc[i] - sc[j] < MARGIN]
    return fin[min(near, key=lambda j: (len(fin[j]["spans"]), -sc[j]))]


def paired_ratio(a: np.ndarray, b: np.ndarray) -> dict[str, float]:
    """``judge_fresh.paired_ratio``: geometric mean of a ÷ b per period (above 1: b better)."""
    d = np.log(np.clip(a, 1e-4, 1e2)) - np.log(np.clip(b, 1e-4, 1e2))
    idx = np.random.default_rng(SEED_BOOT).integers(0, d.size, (BOOT, d.size))
    lo, hi = np.quantile(d[idx].mean(axis=1), [0.025, 0.975])
    return {"ratio": float(np.exp(d.mean())), "lo": float(np.exp(lo)), "hi": float(np.exp(hi)),
            "median": float(np.exp(np.median(d))), "better": float(np.mean(d > 0)),
            "x2_better": float(np.mean(d > math.log(2))),
            "x2_worse": float(np.mean(d < -math.log(2))), "n": int(d.size)}  # fmt: skip


def read(periods: list[dict[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {"periods": len(periods), "by": {}, "pairs": {}}
    err: dict[str, dict[str, np.ndarray]] = {}
    turns = np.array([r["own_turns"] for r in periods])
    for name in ORDER:
        if name not in periods[0]["by"]:
            continue
        found = inv = true = given = 0
        told, got = [], []
        for r in periods:
            d = r["by"][name]
            s = best(d["cands"] + d["path"] + d["fits"], np.array(r["prob"]))
            hit = {j for _i, j in sr.pairs(s["spans"], r["true"], 120.0)}
            found, inv, true = (
                found + len(hit),
                inv + len(s["spans"]) - len(hit),
                true + len(r["true"]),
            )  # noqa: E501
            given += bool(len(s["spans"]))
            told.append(d["told_post"])
            got.append(s["err"])
        t, g = np.array(told), np.array(got)
        err[name] = {"told": t, "splitter": g}
        out["by"][name] = {"found": found, "true": true, "invented": inv,
                           "given_a_turn": given / len(periods),
                           "told_median": np.median(t, axis=0).tolist(),
                           "splitter_median": np.median(g, axis=0).tolist()}  # fmt: skip
    change = np.array([any(k[1] for k in r.get("kinds", [])) for r in periods])
    groups = {"all": np.ones(len(periods), bool), "no ownship turn in the period": turns == 0,
              "an ownship turn in the period": turns > 0,
              "the target changes speed": change, "the target holds its speed": ~change}  # fmt: skip
    for name in ORDER[1:]:
        if name not in err:
            continue
        for what in ("told", "splitter"):
            for gname, m in groups.items():
                if m.sum() < 8:
                    continue
                out["pairs"][f"{what} | {name} | {gname}"] = {
                    q: paired_ratio(err["none"][what][m, j], err[name][what][m, j])
                    for j, q in enumerate(("range", "course", "speed"))
                }
    return out


def table(res: dict[str, Any]) -> list[str]:
    lines = ["# A speed hint for the target: development readings", ""]
    for k, v in res.items():
        lines += [f"## {k}: {v['periods']} periods", "",
                  "| given | told the true turns: range % | course ° | speed m/s | splitter: "
                  "range % | course ° | speed m/s | found | invented | periods given a turn |",
                  "|---|---|---|---|---|---|---|---|---|---|"]  # fmt: skip
        for n, x in v["by"].items():
            t, s = x["told_median"], x["splitter_median"]
            lines.append(
                f"| {TITLE[n]} | {100 * t[0]:.1f} | {t[1]:.1f} | {t[2]:.2f} | {100 * s[0]:.1f} | "
                f"{s[1]:.1f} | {s[2]:.2f} | {x['found']} of {x['true']} | {x['invented']} | "
                f"{x['given_a_turn']:.2f} |"
            )
        lines += ["", "| bearings only ÷ with the hint (above 1: the hint helps) | periods | range "
                  "| median | better / 2x better / 2x worse | course | speed |",
                  "|---|---|---|---|---|---|---|"]  # fmt: skip
        for n, p in v["pairs"].items():
            what, name, gname = n.split(" | ")
            r = p["range"]
            lines.append(
                f"| {what}, {TITLE[name]}, {gname} | {r['n']} | {r['ratio']:.2f} "
                f"[{r['lo']:.2f}, {r['hi']:.2f}] | {r['median']:.2f} | {r['better']:.2f} / "
                f"{r['x2_better']:.2f} / {r['x2_worse']:.2f} | {p['course']['ratio']:.2f} "
                f"[{p['course']['lo']:.2f}, {p['course']['hi']:.2f}] | {p['speed']['ratio']:.2f} "
                f"[{p['speed']['lo']:.2f}, {p['speed']['hi']:.2f}] |"
            )
        lines.append("")
    return lines


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--plan")
    a = ap.parse_args()
    data: dict[str, list[dict[str, Any]]] = {}
    for f in sorted(Path(a.shards).glob("*.json")):
        z = json.loads(f.read_text())
        if z.get("periods") and "by" in z["periods"][0]:
            data.setdefault(z["split"], []).extend(z["periods"])
    res: dict[str, Any] = {k: read(v) for k, v in data.items()}
    lines = table(res)
    if a.plan:  # a registered check: each rule's verdict, from the plan written beforehand
        plan = json.loads(Path(a.plan).read_text())
        lines += [
            "## Rules",
            "",
            "| rule | what | periods | ratio | holds |",
            "|---|---|---|---|---|",
        ]
        verdicts = {}
        for rule in plan["rules"]:
            r = res[rule["split"]]["pairs"][f"splitter | {rule['hint']} | all"]["range"]
            ok = bool(r["lo"] > rule["above"])
            verdicts[rule["name"]] = {**rule, **r, "holds": ok}
            lines.append(f"| {rule['name']} | {rule['what']} | {r['n']} | {r['ratio']:.3f} "
                         f"[{r['lo']:.3f}, {r['hi']:.3f}] | {'yes' if ok else 'no'} |")  # fmt: skip
        lines.append("")
        res["rules"] = verdicts
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "summary.json").write_text(json.dumps(res, indent=1))
    (out / "tables.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
