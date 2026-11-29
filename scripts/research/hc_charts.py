"""Spec 041 slides: three SVG charts from committed JSON only.

    uv run python scripts/research/hc_charts.py --out-dir site/static/img/2026-11-29-harden-cut-control

* ``held.svg``: share of held-course engagements with a false manoeuvre, by system and
  bearing-error condition (seed 375).
* ``trade.svg``: the development grid (seed 321): false-declaration rate under the primary
  condition against range error relative to the unhardened control, one point a setting.
* ``systems.svg``: each system ÷ the solve told the true manoeuvre times in range (seed 375).

Inputs: ``experiments/20261129-hc/held.json``, ``experiments/20261129-hc/man/summary.json``,
``experiments/20261129-hc-dev/summary.json``. Writes ``<fig>.svg.json`` beside each figure.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INPUTS = [Path("experiments/20261129-hc/held.json"), Path("experiments/20261129-hc/man/summary.json"),
          Path("experiments/20261129-hc-dev/summary.json")]  # fmt: skip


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
    held, man, dev = (json.loads((ROOT / p).read_text()) for p in INPUTS)
    green, orange, purple, grey = ESTIMATORS[0], ESTIMATORS[1], ESTIMATORS[2], ESTIMATORS[3]

    def side(name: str, note: str) -> None:
        doc = {"figure": f"{name}.svg", "script": "scripts/research/hc_charts.py",
               "inputs": {str(p): hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in INPUTS},
               "note": note, "git_commit": g.commit, "git_dirty": g.dirty}  # fmt: skip
        (out / f"{name}.svg.json").write_text(json.dumps(doc, indent=1) + "\n")

    with plt.rc_context(STYLE):
        fig, ax = plt.subplots(figsize=(9, 3.8))
        conds = (("off", "clean"), ("out-central", "outliers"), ("corr-central", "correlated"),
                 ("all-central", "primary"))  # fmt: skip
        systems = (("c2", "C″", grey), ("c2-edit", "C, edited bearings", purple),
                   ("cut-ctl", "cut control", orange), ("cut-hard", "hardened", green))  # fmt: skip
        x = np.arange(len(conds))
        for i, (key, label, colour) in enumerate(systems):
            v = [held[c]["systems"][key]["rate"] for c, _ in conds]
            lo = [held[c]["systems"][key]["ci"][0] for c, _ in conds]
            hi = [held[c]["systems"][key]["ci"][1] for c, _ in conds]
            xs = x + (i - 1.5) * 0.2
            ax.bar(xs, v, 0.2, color=colour, label=label)
            ax.vlines(xs, lo, hi, color="black", lw=1.0)
        ax.set_xticks(x, [n for _, n in conds])
        ax.set_ylabel("share of quiet targets given a false manoeuvre")
        ax.set_ylim(0, 1)
        ax.legend(frameon=False, ncol=4, loc="upper left")
        fig.tight_layout()
        fig.savefig(out / "held.svg")
        plt.close(fig)
        side("held", "297 held-course engagements a condition, seed 375; 95% intervals.")

        fig, ax = plt.subplots(figsize=(7.5, 4.2))
        chosen = dev["chosen"]
        for t in dev["grid"]:
            fx = t["held"]["all-central"]["rate"]
            fy = max(t["man"]["off"][0]["ratio"], t["man"]["all-central"][0]["ratio"])
            if fy > 1.6:
                continue
            gated = t["setting"][2] is not None
            ax.scatter(fx, fy, s=18, color=grey if gated else purple, alpha=0.7,
                       label=("with a scan gate" if gated else "margin and quiet probability only"))  # fmt: skip
            if t["setting"] == chosen:
                ax.scatter(fx, fy, s=120, facecolors="none", edgecolors=green, linewidths=2.0,
                           label="chosen")  # fmt: skip
            if t["setting"] == [1, 0.01, None]:
                ax.scatter(fx, fy, s=120, facecolors="none", edgecolors=orange, linewidths=2.0,
                           label="unhardened")  # fmt: skip
        ax.axhline(float(dev["protocol"]["accuracy_line"]), color="black", lw=0.8, ls="--")
        handles, labels = ax.get_legend_handles_labels()
        seen: dict[str, object] = {}
        for h, lb in zip(handles, labels, strict=True):
            seen.setdefault(lb, h)
        ax.legend(seen.values(), seen.keys(), frameon=False)
        ax.set_xlabel("false manoeuvres on quiet targets, primary errors")
        ax.set_ylabel("range error ÷ unhardened (worse of clean, primary)")
        fig.tight_layout()
        fig.savefig(out / "trade.svg")
        plt.close(fig)
        side("trade", "Development grid on spent seed 321; settings over 1.6 not shown.")

        fig, axes = plt.subplots(1, 2, figsize=(10, 3.0), sharey=True)
        rows = (("cut-ctl", "cut control", orange), ("cut-hard", "hardened", green),
                ("c2-edit", "C, edited bearings", purple), ("c2-robust", "C″-robust", grey))  # fmt: skip
        for ax, (cond, title) in zip(axes, (("off", "clean bearings"), ("all-central", "primary errors")),
                                     strict=True):  # fmt: skip
            y = np.arange(len(rows))[::-1]
            for yi, (key, _label, colour) in zip(y, rows, strict=True):
                r = man[cond][key]["all"]["range"]
                ax.barh(yi, r["ratio"], color=colour, height=0.65)
                ax.plot([r["lo"], r["hi"]], [yi, yi], color="white", lw=2.2)
                ax.plot([r["lo"], r["hi"]], [yi, yi], color="black", lw=1.0)
            ax.set_yticks(y, [lb for _, lb, _ in rows])
            ax.axvline(1.0, color="black", lw=0.8)
            ax.set_title(title)
            ax.set_xlabel("system ÷ told-truth solve, range error")
        fig.tight_layout()
        fig.savefig(out / "systems.svg")
        plt.close(fig)
        side("systems", "Paired per engagement, 500 engagements of seed 375, 95% intervals.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
