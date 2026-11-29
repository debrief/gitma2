"""Spec 042 slides: three SVG charts from the development record's summary only.

    uv run python scripts/research/gc_charts.py --out-dir site/static/img/2026-11-30-following-gate

* ``frontier.svg``: every setting of the grid: the larger of the two mixes' false-manoeuvre
  rates on quiet targets against the worst range cost over six manoeuvring conditions.
* ``told.svg``: false manoeuvres on quiet targets by condition for the hardened control, the
  selected following gate and a one-level gate told the condition (its best threshold within
  the 3% cost line).
* ``sees.svg``: how often each flag fires on quiet targets, by condition.

Input: ``experiments/20261129-gc-dev/summary.json`` (spent seeds 321 and 375). Writes
``<fig>.svg.json`` beside each figure.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INPUT = Path("experiments/20261129-gc-dev/summary.json")
NAMES = (("off", "clean"), ("out-central", "outliers"), ("corr-central", "correlated"),
         ("bias-central", "slow bias"), ("all-central", "primary"),
         ("cbs-central", "primary,\nno outliers"))  # fmt: skip


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out-dir", required=True)
    a = ap.parse_args(argv)

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    from tma2.data.provenance import read_git_provenance
    from tma2.report.plots import ESTIMATORS, STYLE

    g = read_git_provenance()  # before writing anything
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    s = json.loads((ROOT / INPUT).read_text())
    green, orange, purple, grey = ESTIMATORS[0], ESTIMATORS[1], ESTIMATORS[2], ESTIMATORS[3]
    line = float(s["protocol"]["selection"]["cost_line"])
    hard_h = {c: s["systems"]["held"][c]["cut-hard"]["rate"] for c, _ in NAMES}
    hard_c = max(s["systems"]["man"][c]["hard_over_ctl"][0]["ratio"] for c, _ in NAMES)

    def side(name: str, note: str) -> None:
        doc = {"figure": f"{name}.svg", "script": "scripts/research/gc_charts.py",
               "inputs": {str(INPUT): hashlib.sha256((ROOT / INPUT).read_bytes()).hexdigest()},
               "note": note, "git_commit": g.commit, "git_dirty": g.dirty}  # fmt: skip
        (out / f"{name}.svg.json").write_text(json.dumps(doc, indent=1) + "\n")

    def mix(t: dict) -> float:  # type: ignore[type-arg]
        return max(t["held"]["all-central"], t["held"]["cbs-central"])

    with plt.rc_context(STYLE):
        fig, ax = plt.subplots(figsize=(9.5, 4.2))
        for t in s["grid"]:
            st = t["setting"]
            kind = ("uses the wild-bearing flag" if "edits" in st
                    else "uses the correlation flag only" if "share" in st
                    else "one threshold or none")  # fmt: skip
            colour = {
                "uses the wild-bearing flag": orange,
                "uses the correlation flag only": purple,
            }.get(kind, grey)
            ax.scatter(max(t["man"].values()), mix(t), s=16, color=colour, alpha=0.7, label=kind)
            if st == s["selected"]:
                ax.scatter(max(t["man"].values()), mix(t), s=130, facecolors="none",
                           edgecolors=green, linewidths=2.0, label="selected by the rule")  # fmt: skip
        ax.scatter(hard_c, max(hard_h["all-central"], hard_h["cbs-central"]), s=90, marker="s",
                   facecolors="none", edgecolors="black", linewidths=1.6,
                   label="hardened control (spec 041)")  # fmt: skip
        ax.axvline(line, color="black", lw=0.8, ls="--")
        ax.axhline(0.5 * s["hard_false_primary"], color="black", lw=0.8, ls=":")
        handles, labels = ax.get_legend_handles_labels()
        seen: dict[str, object] = {}
        for h, lb in zip(handles, labels, strict=True):
            seen.setdefault(lb, h)
        ax.legend(
            seen.values(),
            seen.keys(),
            frameon=False,
            fontsize=8,
            loc="upper left",
            bbox_to_anchor=(1.01, 1.0),
        )
        ax.set_xlabel("worst range cost over six manoeuvring conditions (÷ cut control)")
        ax.set_ylabel("false manoeuvres on quiet targets\n(worse of the two mixes)")
        fig.tight_layout()
        fig.savefig(out / "frontier.svg")
        plt.close(fig)
        side("frontier", "216 settings, seeds 321 and 375 pooled. Dashed: the 3% selection line. "
             "Dotted: half the hardened control's rate under the primary condition.")  # fmt: skip

        told = {}
        for c, _ in NAMES:
            ok = [(v["held"][c], v["man"][c]) for v in s["one_level"].values()
                  if v["man"][c] <= line]  # fmt: skip
            told[c] = min(ok)[0]
        sel = next(t for t in s["grid"] if t["setting"] == s["selected"])
        fig, ax = plt.subplots(figsize=(9, 3.8))
        x = np.arange(len(NAMES))
        series = (("hardened control", [hard_h[c] for c, _ in NAMES], grey),
                  ("following gate (selected)", [sel["held"][c] for c, _ in NAMES], purple),
                  ("one-level gate told the condition", [told[c] for c, _ in NAMES], green))  # fmt: skip
        for i, (label, v, colour) in enumerate(series):
            ax.bar(x + (i - 1) * 0.27, v, 0.27, color=colour, label=label)
        ax.set_xticks(x, [n for _, n in NAMES])
        ax.set_ylabel("share of quiet targets given a false manoeuvre")
        ax.legend(frameon=False)
        fig.tight_layout()
        fig.savefig(out / "told.svg")
        plt.close(fig)
        side("told", "Seeds 321 and 375 pooled (297 to 594 held-course engagements a condition). "
             "The told gate uses, per condition, its best single threshold within the 3% line.")  # fmt: skip

        fl = s["systems"]["flags"]["held"]
        fig, ax = plt.subplots(figsize=(9, 3.6))
        series2 = (
            ("a wild bearing was edited out", "edits_1", orange),
            ("estimated correlated share ≥ 0.2", "share_0.2", purple),
        )
        for i, (label, key, colour) in enumerate(series2):
            ax.bar(x + (i - 0.5) * 0.36, [fl[c][key] for c, _ in NAMES], 0.36, color=colour,
                   label=label)  # fmt: skip
        for xi, (c, _) in zip(x, NAMES, strict=True):
            ax.text(xi, 1.03, f"null 95%: {fl[c]['scan_p95']:.0f}", ha="center", fontsize=8)
        ax.set_xticks(x, [n for _, n in NAMES])
        ax.set_ylim(0, 1.12)
        ax.set_ylabel("share of scored moments flagged")
        ax.legend(frameon=False, loc="center left")
        fig.tight_layout()
        fig.savefig(out / "sees.svg")
        plt.close(fig)
        side("sees", "Quiet targets, seeds 321 and 375 pooled. Above each group: the 95th "
             "percentile of the split scan's statistic on those targets.")  # fmt: skip
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
