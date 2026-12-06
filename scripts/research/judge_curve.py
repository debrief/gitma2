"""Spec 051, the trained judge: every model's cap at every threshold on the files of
``judge_fresh.py shard``, with the cost and the gains each threshold buys, and the choice of a
threshold by the rule of ``configs/judge/protocol-2.json``.

For a model and a threshold, per condition: quiet periods given a manoeuvre, manoeuvres invented
and missed, the matched margin of the control (the smallest whose misses are at least the
cap's), E1 and E2 against it, and C1 (range error, control at margin 1 ÷ cap) with a period
bootstrap. ``choose``: the highest threshold whose C1 lower limit is at least the line under
every condition that has manoeuvring periods.

    python scripts/research/judge_curve.py --shards <dir> --out <dir> [--line 0.95] [--title ..]
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import numpy as np
from judge_fresh import CONDITIONS, paired_ratio, rate_ratio
from judge_step0 import THRESHOLDS, capped
from nullscan_margins import MARGINS, by_margin


def load(shards: str) -> tuple[dict, dict]:
    data: dict[tuple[str, str], list[dict]] = {}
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


def curve(data: dict, cnt: dict) -> dict[str, Any]:
    res: dict[str, Any] = {}
    for cond in CONDITIONS:
        q, m = data.get(("quiet", cond), []), data.get(("man2", cond), [])
        if not q:
            continue
        cq, cm = cnt[("quiet", cond)], cnt.get(("man2", cond), {})
        ctl = {
            f"{g:g}": {
                "quiet_false": sum(by_margin(r, g)["manoeuvres"] > 0 for r in q) / len(q),
                "invented": sum(by_margin(r, g)["invented"] for r in m) if m else None,
                "missed": sum(by_margin(r, g)["missed"] for r in m) if m else None,
            }
            for g in MARGINS
        }
        out: dict[str, Any] = {"control": ctl, "models": {}, "quiet_periods": len(q),
                               "man2_periods": len(m)}  # fmt: skip
        for mn in cq:
            rows: dict[str, Any] = {}
            for th in THRESHOLDS:
                capq = [capped(r, cq[mn][str(r["ordinal"])][f"{th:g}"]) for r in q]
                e: dict[str, Any] = {
                    "quiet_false": sum(x["manoeuvres"] > 0 for x in capq) / len(q),
                    "E1_at_margin1": rate_ratio(
                        np.array([by_margin(r, 1.0)["manoeuvres"] > 0 for r in q], dtype=float),
                        np.array([x["manoeuvres"] > 0 for x in capq], dtype=float),
                    ),
                }
                if m:
                    capm = [capped(r, cm[mn][str(r["ordinal"])][f"{th:g}"]) for r in m]
                    missed = sum(x["missed"] for x in capm)
                    ok = [g for g in MARGINS
                          if sum(by_margin(r, g)["missed"] for r in m) >= missed]  # fmt: skip
                    g = min(ok) if ok else max(MARGINS)
                    e.update(
                        invented=sum(x["invented"] for x in capm),
                        missed=missed,
                        matched_margin=g,
                        E1=rate_ratio(
                            np.array([by_margin(r, g)["manoeuvres"] > 0 for r in q], dtype=float),
                            np.array([x["manoeuvres"] > 0 for x in capq], dtype=float),
                        ),
                        E2=rate_ratio(
                            np.array([by_margin(r, g)["invented"] for r in m], dtype=float),
                            np.array([x["invented"] for x in capm], dtype=float),
                        ),
                        C1=paired_ratio(
                            np.array([by_margin(r, 1.0)["abs_log_range"] for r in m]),
                            np.array([x["abs_log_range"] for x in capm]),
                        ),
                        C1_matched=paired_ratio(
                            np.array([by_margin(r, g)["abs_log_range"] for r in m]),
                            np.array([x["abs_log_range"] for x in capm]),
                        ),
                    )
                rows[f"{th:g}"] = e
            out["models"][mn] = rows
        res[cond] = out
    return res


def choose(res: dict[str, Any], model: str, line: float) -> float | None:
    """The highest threshold whose C1 lower limit is at least ``line`` under every condition
    with manoeuvring periods (None: no threshold passes)."""
    ok = [
        th for th in THRESHOLDS
        if all("C1" not in c["models"][model][f"{th:g}"]
               or c["models"][model][f"{th:g}"]["C1"]["lo"] >= line for c in res.values())
    ]  # fmt: skip
    return max(ok) if ok else None


def tables(res: dict[str, Any], title: str, line: float) -> list[str]:
    f3 = lambda c: f"{c['ratio']:.3f} [{c['lo']:.3f}, {c['hi']:.3f}]"  # noqa: E731
    lines = [f"# {title}", "", "Generated by `scripts/research/judge_curve.py`.", ""]
    for cond, out in res.items():
        lines += [f"## {CONDITIONS[cond]} ({out['quiet_periods']} quiet periods, "
                  f"{out['man2_periods']} Annex B periods)", "",
                  "| Rule | Quiet periods given a manoeuvre | Invented | Missed | Matched margin "
                  "| E1 | E2 | C1 (against margin 1) | median | twice as bad | C1 (matched) |",
                  "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]  # fmt: skip
        d = lambda v: "-" if v is None else str(v)  # noqa: E731
        for g, c in out["control"].items():
            lines.append(f"| control, margin {g} | {c['quiet_false']:.3f} | {d(c['invented'])} | "
                         f"{d(c['missed'])} | | | | | | | |")  # fmt: skip
        for mn, rows in out["models"].items():
            for th, e in rows.items():
                if "C1" in e:
                    lines.append(
                        f"| {mn}, cap at {th} | {e['quiet_false']:.3f} | {e['invented']} | "
                        f"{e['missed']} | {e['matched_margin']:g} | {f3(e['E1'])} | "
                        f"{f3(e['E2'])} | {f3(e['C1'])} | {e['C1']['median_unit_ratio']:.2f} | "
                        f"{e['C1']['share_2x_worse']:.2f} | {f3(e['C1_matched'])} |"
                    )
                else:
                    lines.append(f"| {mn}, cap at {th} | {e['quiet_false']:.3f} | - | - | | "
                                 f"{f3(e['E1_at_margin1'])} (margin 1) | | | | | |")  # fmt: skip
        lines.append("")
    lines += ["## Threshold by the rule", ""]
    models = sorted({mn for out in res.values() for mn in out["models"]})
    for mn in models:
        t = choose(res, mn, line)
        lines.append(f"- `{mn}`: highest threshold with C1's lower limit at least {line:g} "
                     f"under every condition: {'none' if t is None else f'{t:g}'}")  # fmt: skip
    return lines + [""]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--shards", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--line", type=float, default=0.95)
    ap.add_argument("--title", default="Spec 051: the cap at every threshold")
    a = ap.parse_args()
    res = curve(*load(a.shards))
    models = sorted({mn for out in res.values() for mn in out["models"]})
    outd = Path(a.out)
    outd.mkdir(parents=True, exist_ok=True)
    (outd / "curve.json").write_text(
        json.dumps({"line": a.line, "chosen": {mn: choose(res, mn, a.line) for mn in models},
                    "conditions": res}, indent=1) + "\n"
    )  # fmt: skip
    text = "\n".join(tables(res, a.title, a.line))
    (outd / "curve.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
