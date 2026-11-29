"""Spec 041: declared against true manoeuvres, matched one to one, with a chance rate.

    uv run python scripts/research/hc_match.py --omit <dir of omit-*.json> \
        --runs <dir with <condition>/{segmentations,predictions}> --out <record> \
        --systems c2,c2-edit,cut-ctl,cut-hard [--thresholds '{"all-central": 115}']

For each system, at the last scored row by which a true change had begun (spec 040's reading
point, with its known limit), declared transitions are matched to true changes one to one:
candidates are declared spans overlapping [start − 120 s, end + 120 s], taken greedily by
nearest midpoint, each declared span used once. Reported: changes missed, overall and among
detectable ones (spec 040's omission cost), by time since the change ended; declared spans
matched to no change, a row; and the chance rate: the share of true changes "found" when each
engagement's changes are laid over the next engagement's declarations.
"""

from __future__ import annotations

import argparse
import glob
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from sl_e1 import _declared, _segments, _share  # noqa: E402

DT, TOL = 10.0, 120.0
BANDS = (("still in progress or under 5 min", -1e9, 30), ("5 to 15 min", 30, 90),
         ("over 15 min", 90, 1e9))  # fmt: skip


def match(ms: list[dict[str, Any]], spans: list[tuple[int, int]]) -> tuple[list[bool], int]:
    """(found flag per true change, declared spans left unmatched)."""
    pairs = []
    for i, m in enumerate(ms):
        lo, hi = m["start_index"] - TOL / DT, m["end_index"] + TOL / DT
        mid = 0.5 * (m["start_index"] + m["end_index"])
        for j, (a, b) in enumerate(spans):
            if a <= hi and b >= lo:
                pairs.append((abs(0.5 * (a + b) - mid), i, j))
    found, used = [False] * len(ms), set()
    for _d, i, j in sorted(pairs):
        if not found[i] and j not in used:
            found[i] = True
            used.add(j)
    return found, len(spans) - len(used)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--omit", required=True)
    ap.add_argument("--runs", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--systems", required=True)
    ap.add_argument("--thresholds", default="{}")
    a = ap.parse_args()
    thr = json.loads(a.thresholds)
    rng = np.random.default_rng(41)
    summary: dict[str, Any] = {}
    lines = ["# Declared against true manoeuvres, one to one", ""]
    conds = sorted({json.loads(Path(p).read_text())["header"]["condition"]
                    for p in glob.glob(f"{a.omit}/omit-*-00000.json")})  # fmt: skip
    for cond in conds:
        t = float(thr.get(cond, 25.0))
        run = Path(a.runs) / cond
        engs = [e for path in sorted(glob.glob(f"{a.omit}/omit-{cond}-*.json"))
                for e in json.loads(Path(path).read_text())["engagements"]]  # fmt: skip
        lines += [f"## {cond}", "", f"Detectable: omission cost at least {t:g} at the row.", "",
                  "| system | changes | missed | detectable, missed | undetectable, missed | "
                  "unmatched declared a row | chance found | "
                  + " | ".join(f"detectable missed, {b[0]}" for b in BANDS) + " |",
                  "|---|---|---|---|---|---|---|" + "---|" * len(BANDS)]  # fmt: skip
        summary[cond] = {}
        for s in a.systems.split(","):
            seg = run / "segmentations" / f"{s}.ndjson.gz"
            tab = _segments(seg) if seg.exists() else _declared(run / "predictions", s)
            if not tab:
                continue
            rows: list[dict[str, Any]] = []
            extra: list[int] = []
            chance: list[bool] = []
            for n, e in enumerate(engs):
                ms, scored = e["manoeuvres"], e["cutoffs"]["scored"]
                other = engs[(n + 1) % len(engs)]
                for k in scored:
                    spans = tab.get((e["ordinal"], k))
                    if spans is None:
                        continue
                    begun = [
                        j for j in range(len(ms)) if e["costs"][str(k)]["plain"][j] is not None
                    ]
                    found, left = match([ms[j] for j in begun], spans)
                    extra.append(left)
                    if k == scored[-1] and other["cutoffs"]["scored"]:
                        # chance: this engagement's changes over the next engagement's
                        # declarations at its own last scored row, both cut at the earlier row
                        ko = other["cutoffs"]["scored"][-1]
                        osp = tab.get((other["ordinal"], ko))
                        kk = min(k, ko)
                        mine = [m for m in ms if m["start_index"] <= kk]
                        if osp is not None and mine:
                            chance += match(mine, [x for x in osp if x[1] <= kk])[0]
                    for j, f in zip(begun, found, strict=True):
                        last = max(q for q in scored if e["costs"][str(q)]["plain"][j] is not None)
                        if k != last:
                            continue
                        c = max(float(e["costs"][str(k)]["plain"][j]), 0.0)
                        rows.append({"ordinal": e["ordinal"], "found": f, "det": c >= t,
                                     "since": k - ms[j]["end_index"]})  # fmt: skip

            def missed(sub: list[dict[str, Any]]) -> dict[str, Any]:
                return _share([{**r, "det": not r["found"]} for r in sub], lambda r: True, rng)

            res = {
                "all": missed(rows),
                "detectable": missed([r for r in rows if r["det"]]),
                "undetectable": missed([r for r in rows if not r["det"]]),
                "unmatched_per_row": float(np.mean(extra)) if extra else None,
                "rows_with_unmatched": float(np.mean(np.asarray(extra) > 0)) if extra else None,
                "chance_found": float(np.mean(chance)) if chance else None,
                "by_time": {b[0]: missed([r for r in rows if r["det"] and b[1] <= r["since"] < b[2]])
                            for b in BANDS},
            }  # fmt: skip
            summary[cond][s] = res

            def f(x: dict[str, Any]) -> str:
                if not x.get("n"):
                    return "none"
                return f"{x['share']:.3f} [{x['ci'][0]:.3f}, {x['ci'][1]:.3f}] (n {x['n']})"

            lines.append(
                f"| {s} | {res['all']['n']} | {f(res['all'])} | {f(res['detectable'])} | "
                f"{f(res['undetectable'])} | {res['unmatched_per_row']:.2f} | "
                f"{res['chance_found']:.3f} | "
                + " | ".join(f(res["by_time"][b[0]]) for b in BANDS)
                + " |"
            )
        lines.append("")
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "match.json").write_text(json.dumps(summary, indent=1) + "\n")
    (out / "match.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
