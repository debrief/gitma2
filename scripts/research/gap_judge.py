"""The long-gap fine-tune against its pass mark (configs/split/gap-check.json).

    python scripts/research/gap_judge.py <today rows dir> <new rows dir> [out.json]

``today``: the rows of experiments/20270101-history-curve (today's model and the search: the
history curve ``<split>.json`` and the gap case ``<split>.gap.json`` for real and realL).
``new``: the same files for the new model (``hist_curve.py run`` without ``--search``). Ratios are
geometric means over engagements of median |ln range ratio| on the last 30 minutes; the bootstrap
draws engagements, an engagement's real and realL rows together.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import numpy as np

SPLITS = ("real", "realL")
DRAWS = 4000


def load(d: str, suffix: str) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for s in SPLITS:
        f = Path(d) / f"{s}{suffix}.json"
        if f.exists():
            out.update(json.loads(f.read_text()))
    return out


def ratio(
    num: dict[str, float], den: dict[str, float], splits: tuple[str, ...] = SPLITS
) -> dict[str, Any]:
    """Geometric mean of num ÷ den over the keys both hold, clustered by engagement ordinal."""
    keys = [k for k in num if k in den and k.rsplit("-", 1)[0] in splits]
    lr = np.array([np.log(max(num[k], 1e-6) / max(den[k], 1e-6)) for k in keys])
    ords = np.array([int(k.rsplit("-", 1)[1]) for k in keys])
    uniq = np.unique(ords)
    rows = [np.flatnonzero(ords == o) for o in uniq]
    rng = np.random.default_rng(1)
    boot = np.empty(DRAWS)
    for i in range(DRAWS):
        pick = np.concatenate([rows[j] for j in rng.integers(0, len(uniq), len(uniq))])
        boot[i] = lr[pick].mean()
    return {
        "n": len(keys), "gm": float(np.exp(lr.mean())),
        "lo": float(np.exp(np.percentile(boot, 2.5))),
        "hi": float(np.exp(np.percentile(boot, 97.5))),
        "median": float(np.exp(np.median(lr))), "better": float(np.mean(lr > 0)),
        "twice_as_good": float(np.mean(lr > np.log(2))),
        "twice_as_bad": float(np.mean(lr < -np.log(2))),
    }  # fmt: skip


def cover(rows: dict[str, dict[str, Any]], h: str, splits: tuple[str, ...] = SPLITS) -> float:
    return float(np.mean([r["cover"][h] for k, r in rows.items() if k.rsplit("-", 1)[0] in splits]))


def col(rows: dict[str, dict[str, Any]], system: str, h: str, q: int = 0) -> dict[str, float]:
    return {k: r[system][h][q] for k, r in rows.items() if h in r[system]}


def fmt(r: dict[str, Any]) -> str:
    return (f"{r['gm']:.3f} [{r['lo']:.3f}, {r['hi']:.3f}] (median {r['median']:.2f}; better "
            f"{r['better']:.2f}, twice as good {r['twice_as_good']:.2f}, twice as bad "
            f"{r['twice_as_bad']:.2f}; n {r['n']})")  # fmt: skip


def main(today: str, new: str, out: str | None = None) -> None:
    t_curve, t_gap = load(today, ""), load(today, ".gap")
    n_curve, n_gap = load(new, ""), load(new, ".gap")
    res: dict[str, Any] = {"lines": {}, "beside": {}}
    g1 = ratio(col(t_gap, "search", "gap"), col(n_gap, "model", "gap"))
    g2 = ratio(col(t_curve, "model", "30"), col(n_gap, "model", "gap"))
    g3 = cover(n_gap, "gap")
    g4 = ratio(col(t_curve, "model", "120"), col(n_curve, "model", "120"))
    g4c = cover(n_curve, "120")
    res["lines"] = {
        "G1": {**g1, "holds": g1["gm"] >= 1.10 and g1["lo"] > 1.0},
        "G2": {**g2, "holds": g2["gm"] >= 1.10 and g2["lo"] > 1.0},
        "G3": {"cover": g3, "holds": g3 >= 0.85},
        "G4": {**g4, "cover": g4c, "holds": g4["gm"] >= 0.95 and g4c >= 0.85},
    }
    print("## The pass mark\n")
    print("| line | reading | holds |\n|---|---|---|")
    print(
        f"| G1 joined search ÷ new model, with the gap | {fmt(g1)} | {res['lines']['G1']['holds']} |"
    )
    print(f"| G2 today's model on the last period alone ÷ new model with the gap | {fmt(g2)} | "
          f"{res['lines']['G2']['holds']} |")  # fmt: skip
    print(
        f"| G3 new model's 90% range band, with the gap | {g3:.3f} | {res['lines']['G3']['holds']} |"
    )
    print(f"| G4 every bearing: today's ÷ new model; new model's 90% band | {fmt(g4)}; {g4c:.3f} | "
          f"{res['lines']['G4']['holds']} |")  # fmt: skip
    print(f"\nAll hold: {all(v['holds'] for v in res['lines'].values())}\n")
    print("## Beside the lines\n")
    for s in SPLITS:
        one = (s,)
        b: dict[str, Any] = {
            "G1": ratio(col(t_gap, "search", "gap"), col(n_gap, "model", "gap"), one),
            "G2": ratio(col(t_curve, "model", "30"), col(n_gap, "model", "gap"), one),
            "G3": cover(n_gap, "gap", one),
            "G4": ratio(col(t_curve, "model", "120"), col(n_curve, "model", "120"), one),
            "today_gap_over_new_gap": ratio(col(t_gap, "model", "gap"), col(n_gap, "model", "gap"), one),
            "new_gap_over_new_every": ratio(col(n_gap, "model", "gap"), col(n_curve, "model", "120"), one),
            "search_gap_over_search_every": ratio(col(t_gap, "search", "gap"), col(t_curve, "search", "120"), one),
        }  # fmt: skip
        for q, name in ((1, "course"), (2, "speed")):
            b[f"G1_{name}"] = ratio(
                col(t_gap, "search", "gap", q), col(n_gap, "model", "gap", q), one
            )
        for h in ("30", "60", "90", "120"):
            b[f"curve_{h}"] = ratio(col(t_curve, "model", h), col(n_curve, "model", h), one)
        med = {
            "search_joined": float(np.median(list(col({k: v for k, v in t_gap.items() if k.startswith(s + "-")}, "search", "gap").values()))),
            "today_alone": float(np.median(list(col({k: v for k, v in t_curve.items() if k.startswith(s + "-")}, "model", "30").values()))),
            "today_gap": float(np.median(list(col({k: v for k, v in t_gap.items() if k.startswith(s + "-")}, "model", "gap").values()))),
            "new_gap": float(np.median(list(col({k: v for k, v in n_gap.items() if k.startswith(s + "-")}, "model", "gap").values()))),
            "today_every": float(np.median(list(col({k: v for k, v in t_curve.items() if k.startswith(s + "-")}, "model", "120").values()))),
            "new_every": float(np.median(list(col({k: v for k, v in n_curve.items() if k.startswith(s + "-")}, "model", "120").values()))),
        }  # fmt: skip
        b["median_range_error"] = med
        res["beside"][s] = b
        print(f"### {s}\n")
        print("Median range error: " + ", ".join(f"{k} {v:.3f}" for k, v in med.items()) + "\n")
        for k, v in b.items():
            if isinstance(v, dict) and "gm" in v:
                print(f"- {k}: {fmt(v)}")
            elif isinstance(v, float):
                print(f"- {k}: {v:.3f}")
        print()
    t3, n3 = load(today, ".gap3"), load(new, ".gap3")
    if t3 and n3:
        for s in SPLITS:
            one = (s,)
            a = ratio(col(t3, "search", "gap3"), col(n3, "model", "gap3"), one)
            c = ratio(col(t3, "model", "gap3"), col(n3, "model", "gap3"), one)
            res["beside"][s]["three_periods"] = {"search_over_new": a, "today_over_new": c,
                                                 "cover": cover(n3, "gap3", one)}  # fmt: skip
            print(f"- {s}, three periods: search ÷ new {fmt(a)}; today's ÷ new {fmt(c)}; band "
                  f"{cover(n3, 'gap3', one):.3f}")  # fmt: skip
    if out:
        Path(out).write_text(json.dumps(res, indent=1) + "\n")


if __name__ == "__main__":
    main(*sys.argv[1:])
