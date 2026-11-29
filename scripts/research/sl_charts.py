"""Spec 040 slides: the three quoted records in three SVG charts, from committed JSON only.

    uv run python scripts/research/sl_charts.py --out-dir site/static/img/2026-11-29-steady-leg-headroom

* ``miss-by-cost.svg`` (E1): the share of true changes each system misses, by the change's
  omission cost at the scored row, clean and primary.
* ``scan-null.svg`` (E2): the 95th percentile of the scan maximum on held-course targets, by
  condition and window, wild bearings edited out.
* ``variants.svg`` (E3): each altered structure ÷ the told-truth solve in range, clean and primary.
* ``gap.svg`` (post hoc, after the panel): the told-truth solve without the changes C″ missed,
  the corrected limits, the cut control and C″-robust, each ÷ the told-truth solve.

Inputs: ``experiments/20261129-headroom-e{1,2,3}/summary.json``. Writes ``<fig>.svg.json`` beside
each figure naming the inputs' digests and the commit.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INPUTS = [Path(f"experiments/20261129-headroom-e{i}/summary.json") for i in (1, 2, 3)]
INPUTS.append(Path("experiments/20261129-headroom-summary/supplement-run/summary.json"))
CONDS = (("off", "clean bearings"), ("all-central", "primary mismatch"))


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
    e1, e2, e3, sup = (json.loads((ROOT / p).read_text()) for p in INPUTS)
    green, orange, purple, grey = ESTIMATORS[0], ESTIMATORS[1], ESTIMATORS[2], ESTIMATORS[3]

    def side(name: str, note: str) -> None:
        doc = {
            "figure": f"{name}.svg",
            "script": "scripts/research/sl_charts.py",
            "inputs": {str(p): hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in INPUTS},
            "note": note,
            "git_commit": g.commit,
            "git_dirty": g.dirty,
        }
        (out / f"{name}.svg.json").write_text(json.dumps(doc, indent=1) + "\n")

    with plt.rc_context(STYLE):
        fig, axes = plt.subplots(1, 2, figsize=(10, 3.6), sharey=True)
        systems = (("c2", "C″", grey), ("c2-edit", "C, edited bearings", purple),
                   ("cut-ctl", "cut control", orange))  # fmt: skip
        for ax, (cond, title) in zip(axes, CONDS, strict=True):
            sy = e1["conditions"][cond]["systems"]
            bands = list(sy["c2"]["120"]["miss_rate_by_cost"])
            x = np.arange(len(bands))
            for i, (key, label, colour) in enumerate(systems):
                v = [sy[key]["120"]["miss_rate_by_cost"][b]["missed"] for b in bands]
                ax.bar(x + (i - 1) * 0.27, v, 0.27, color=colour, label=label)
            ns = [sy["c2"]["120"]["miss_rate_by_cost"][b]["n"] for b in bands]
            labels = [b.replace("-inf", "+").replace("-", " to ") for b in bands]
            ax.set_xticks(x, [f"{lb}\n(n {n})" for lb, n in zip(labels, ns, strict=True)])
            ax.set_title(title)
            ax.set_xlabel("omission cost at the scored row (σ² units)")
        axes[0].set_ylabel("share of true changes missed")
        axes[0].legend(frameon=False)
        fig.tight_layout()
        fig.savefig(out / "miss-by-cost.svg")
        plt.close(fig)
        side("miss-by-cost", "1,185 true changes of 500 engagements, seed 374; found within 120 s.")

        fig, ax = plt.subplots(figsize=(9, 3.8))
        conds = (("off", "clean"), ("sigma-central", "σ untold"), ("out-central", "outliers"),
                 ("corr-central", "correlated"), ("bias-central", "bias"),
                 ("all-central", "primary"))  # fmt: skip
        wins = (("whole", "whole history", grey), ("40", "40 min", purple),
                ("20", "20 min", orange), ("12", "12 min", green))  # fmt: skip
        x = np.arange(len(conds))
        for i, (w, label, colour) in enumerate(wins):
            v = [e2["null"][c][f"{w}/edit"]["q95"] for c, _ in conds]
            lo = [e2["null"][c][f"{w}/edit"]["q95_ci"][0] for c, _ in conds]
            hi = [e2["null"][c][f"{w}/edit"]["q95_ci"][1] for c, _ in conds]
            xs = x + (i - 1.5) * 0.2
            ax.bar(xs, v, 0.2, color=colour, label=label)
            ax.vlines(xs, lo, hi, color="black", lw=1.0)
        ax.axhline(25.0, color="black", lw=0.8, ls="--")
        ax.text(len(conds) - 0.45, 26.5, "25", ha="right", fontsize=8)
        ax.set_yscale("log")
        ax.set_xticks(x, [n for _, n in conds])
        ax.set_ylabel("95th percentile of the scan maximum (σ²)")
        ax.legend(frameon=False, ncol=4, loc="upper left")
        fig.tight_layout()
        fig.savefig(out / "scan-null.svg")
        plt.close(fig)
        side(
            "scan-null",
            "299 held-course engagements per condition, seed 374; wild bearings edited.",
        )

        fig, axes = plt.subplots(1, 2, figsize=(10, 4.6), sharey=True)
        rows = (("T-shift-120", "shift −120 s", purple), ("T-shift-60", "shift −60 s", purple),
                ("T-shift+60", "shift +60 s", purple), ("T-shift+120", "shift +120 s", purple),
                ("T-shift+240", "shift +240 s", purple), ("T-len60", "length 60 s", green),
                ("T-len120", "length 120 s", green), ("T-len240", "length 240 s", green),
                ("T-jitter60", "jitter 60 s", green), ("T-det", "detectable only", orange),
                ("T-bounds-soft", "limits (soft)", grey), ("T-bounds", "limits (stiff)", grey),
                ("cut-ctl", "cut control", "black"), ("c2-robust", "C″-robust", "black"))  # fmt: skip
        for ax, (cond, title) in zip(axes, CONDS, strict=True):
            y = np.arange(len(rows))[::-1]
            for yi, (key, _label, colour) in zip(y, rows, strict=True):
                r = e3[cond][key]["all"]["range"]
                ax.barh(yi, r["ratio"], color=colour, height=0.65)
                ax.plot([r["lo"], r["hi"]], [yi, yi], color="white", lw=2.2)
                ax.plot([r["lo"], r["hi"]], [yi, yi], color="black", lw=1.0)
            ax.set_yticks(y, [lb for _, lb, _ in rows])
            ax.axvline(1.0, color="black", lw=0.8)
            ax.axvline(1.3, color="black", lw=0.6, ls=":")
            ax.set_title(title)
            ax.set_xlabel("system ÷ told-truth solve, range error (above 1: worse)")
        fig.tight_layout()
        fig.savefig(out / "variants.svg")
        plt.close(fig)
        side("variants", "Paired per engagement, 500 engagements of seed 374, 95% intervals.")

        fig, axes = plt.subplots(1, 2, figsize=(10, 3.2), sharey=True)
        grows = ((sup, "T-bounds-fixed", "limits on speed and range\n(corrected)", grey),
                 (sup, "T-minus-detmiss", "without the detectable\nchanges C″ missed", orange),
                 (sup, "T-minus-allmiss", "without every change\nC″ missed", orange),
                 (e3, "cut-ctl", "cut control", green),
                 (e3, "c2-robust", "C″-robust", "black"))  # fmt: skip
        for ax, (cond, title) in zip(axes, CONDS, strict=True):
            y = np.arange(len(grows))[::-1]
            for yi, (src, key, _label, colour) in zip(y, grows, strict=True):
                r = src[cond][key]["all"]["range"]
                ax.barh(yi, r["ratio"], color=colour, height=0.65)
                ax.plot([r["lo"], r["hi"]], [yi, yi], color="white", lw=2.2)
                ax.plot([r["lo"], r["hi"]], [yi, yi], color="black", lw=1.0)
            ax.set_yticks(y, [lb for _, _, lb, _ in grows])
            ax.axvline(1.0, color="black", lw=0.8)
            ax.set_title(title)
            ax.set_xlabel("system ÷ told-truth solve, range error")
        fig.tight_layout()
        fig.savefig(out / "gap.svg")
        plt.close(fig)
        side("gap", "Post hoc on spent seed 374; the oracle rows are the told-truth solve altered.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
