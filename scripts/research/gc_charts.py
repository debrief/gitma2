"""Spec 042 slides: four SVG charts from the two development records' summaries only.

    uv run python scripts/research/gc_charts.py --out-dir site/static/img/2026-11-30-following-gate

* ``bysd.svg``: false manoeuvres on quiet targets under the primary condition by the true
  bearing sd over the stated one, for the cut control, the hardened control and the second
  step's gate.
* ``held.svg``: false manoeuvres on quiet targets by condition for the hardened control, the
  first step's gate and the second step's.
* ``frontier.svg``: every setting of the second step's grid: the larger of the two mixes'
  false rates against the worst range cost over seven manoeuvring conditions.
* ``sees.svg``: what the row's estimates read on quiet targets, by condition.

Inputs: ``experiments/20261129-gc-dev/summary.json`` and ``experiments/20261130-gc-dev2/
summary.json`` (spent seeds 321 and 375). Writes ``<fig>.svg.json`` beside each figure.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INPUT = Path("experiments/20261130-gc-dev2/summary.json")
NAMES = (("off", "clean"), ("out-central", "outliers"), ("corr-central", "correlated"),
         ("bias-central", "slow bias"), ("sigma-central", "untold sd"),
         ("all-central", "primary"), ("cbs-central", "primary,\nno outliers"))  # fmt: skip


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
    held = s["systems"]["held"]
    hard_h = {c: held[c]["cut-hard"]["rate"] for c, _ in NAMES}
    hard_c = max(s["systems"]["man"][c]["hard_over_ctl"][0]["ratio"] for c, _ in NAMES)
    first = s["alone"]["the first step's selected gate"]

    def side(name: str, note: str) -> None:
        doc = {"figure": f"{name}.svg", "script": "scripts/research/gc_charts.py",
               "inputs": {str(INPUT): hashlib.sha256((ROOT / INPUT).read_bytes()).hexdigest()},
               "note": note, "git_commit": g.commit, "git_dirty": g.dirty}  # fmt: skip
        (out / f"{name}.svg.json").write_text(json.dumps(doc, indent=1) + "\n")

    def mix(t: dict) -> float:  # type: ignore[type-arg]
        return max(t["held"]["all-central"], t["held"]["cbs-central"])

    with plt.rc_context(STYLE):
        by = s["by_true_sd"]["all-central"]
        bands = list(by)
        labels = ["under 0.9", "0.9 to 1.1", "1.1 to 1.3", "over 1.3"]
        fig, ax = plt.subplots(figsize=(8, 3.8))
        x = np.arange(len(bands))
        for i, (key, label, colour) in enumerate(
            (
                ("cut-ctl", "cut control", orange),
                ("cut-hard", "hardened control", grey),
                ("cut-gate", "gate, second step", green),
            )
        ):
            ax.bar(x + (i - 1) * 0.27, [by[b][key] for b in bands], 0.27, color=colour, label=label)
        ax.set_xticks(
            x, [f"{lb}\n({by[b]['n']} targets)" for lb, b in zip(labels, bands, strict=True)]
        )
        ax.set_xlabel("true bearing sd over the stated one")
        ax.set_ylabel("share of quiet targets given a false manoeuvre")
        ax.legend(frameon=False, loc="upper left")
        fig.tight_layout()
        fig.savefig(out / "bysd.svg")
        plt.close(fig)
        side("bysd", "Held course under the primary condition, seeds 321 and 375 pooled. The "
             "true sd is the truth, used for this reading only.")  # fmt: skip

        fig, ax = plt.subplots(figsize=(9.5, 3.8))
        x = np.arange(len(NAMES))
        series = (("hardened control", [hard_h[c] for c, _ in NAMES], grey),
                  ("gate, first step", [first["held"][c] for c, _ in NAMES], purple),
                  ("gate, second step", [held[c]["cut-gate"]["rate"] for c, _ in NAMES], green))  # fmt: skip
        for i, (label, v, colour) in enumerate(series):
            ax.bar(x + (i - 1) * 0.27, v, 0.27, color=colour, label=label)
        ax.axhline(0.5 * s["hard_false_primary"], color="black", lw=0.8, ls=":")
        ax.set_xticks(x, [n for _, n in NAMES])
        ax.set_ylabel("share of quiet targets given a false manoeuvre")
        ax.legend(frameon=False, loc="upper left")
        fig.tight_layout()
        fig.savefig(out / "held.svg")
        plt.close(fig)
        side("held", "Seeds 321 and 375 pooled (297 to 594 held-course engagements a "
             "condition). Dotted: the stop rule's line, half the hardened control's rate under "
             "the primary condition.")  # fmt: skip

        fig, ax = plt.subplots(figsize=(9.5, 4.2))
        for t in s["grid"]:
            st = t["setting"]
            kind = ("scan ÷ scale" if st.get("norm") else "flag on the scale" if "scale" in st
                    else "no gate")  # fmt: skip
            colour = {"scan ÷ scale": orange, "flag on the scale": purple}.get(kind, grey)
            ax.scatter(max(t["man"].values()), mix(t), s=16, color=colour, alpha=0.7, label=kind)
            if st == s["selected"]:
                ax.scatter(max(t["man"].values()), mix(t), s=130, facecolors="none",
                           edgecolors=green, linewidths=2.0, label="selected by the rule")  # fmt: skip
        ax.scatter(max(first["man"].values()), max(first["held"]["all-central"],
                                                   first["held"]["cbs-central"]),
                   s=90, marker="D", facecolors="none", edgecolors=purple, linewidths=1.6,
                   label="first step's gate")  # fmt: skip
        ax.scatter(hard_c, max(hard_h["all-central"], hard_h["cbs-central"]), s=90, marker="s",
                   facecolors="none", edgecolors="black", linewidths=1.6,
                   label="hardened control (spec 041)")  # fmt: skip
        ax.axvline(line, color="black", lw=0.8, ls="--")
        ax.axvline(1.05, color="black", lw=0.5, ls="--")
        ax.axhline(0.5 * s["hard_false_primary"], color="black", lw=0.8, ls=":")
        handles, labs = ax.get_legend_handles_labels()
        seen: dict[str, object] = {}
        for h, lb in zip(handles, labs, strict=True):
            seen.setdefault(lb, h)
        ax.legend(seen.values(), seen.keys(), frameon=False, fontsize=8, loc="upper left",
                  bbox_to_anchor=(1.01, 1.0))  # fmt: skip
        ax.set_xlabel("worst range cost over seven manoeuvring conditions (÷ cut control)")
        ax.set_ylabel("false manoeuvres on quiet targets\n(worse of the two mixes)")
        fig.tight_layout()
        fig.savefig(out / "frontier.svg")
        plt.close(fig)
        side("frontier", "111 settings of the second step, seeds 321 and 375 pooled. Dashed: "
             "the 3% selection line and the 5% decision line. Dotted: half the hardened "
             "control's rate under the primary condition.")  # fmt: skip

        fl = s["systems"]["flags"]["held"]
        fig, ax = plt.subplots(figsize=(9.5, 3.6))
        series2 = (
            ("a wild bearing was edited out", "edits_1", orange),
            ("stored correlated share ≥ 0.2", "share_0.2", purple),
            ("scale ≥ 1.7", "scale_1.7", green),
        )
        for i, (label, key, colour) in enumerate(series2):
            ax.bar(x + (i - 1) * 0.27, [fl[c][key] for c, _ in NAMES], 0.27, color=colour,
                   label=label)  # fmt: skip
        for xi, (c, _) in zip(x, NAMES, strict=True):
            ax.text(xi, 1.03, f"null 95%: {fl[c]['scan_p95']:.0f}", ha="center", fontsize=8)
        ax.set_xticks(x, [n for _, n in NAMES])
        ax.set_ylim(0, 1.12)
        ax.set_ylabel("share of scored moments flagged")
        ax.legend(frameon=False, loc="center left", fontsize=8)
        fig.tight_layout()
        fig.savefig(out / "sees.svg")
        plt.close(fig)
        side("sees", "Quiet targets, seeds 321 and 375 pooled. Above each group: the 95th "
             "percentile of the split scan's statistic on those targets.")  # fmt: skip
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
