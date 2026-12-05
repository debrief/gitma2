"""Spec 052 slides: three SVG charts from committed development records only.

    PYTHONPATH=src python scripts/research/wander_charts.py --out-dir site/static/img/2026-12-05-course-wander

* ``ranges.svg``: course range over 15-minute windows in quiet stretches, quantiles, for real
  targets, Annex B twins and wander twins (bank v2), on spec 049's validation days.
* ``ratios.svg``: ``ctl`` ÷ ``ctl-w`` in range per period, geometric mean with its day-bootstrap
  interval and the median, by wander intensity k and kind of target.
* ``kinds.svg``: ``ctl``'s error on real tracks over each kind of twin, and wander twin over
  Annex B twin, in range, course and speed.

Inputs: ``experiments/20261205-wander-dev/twin-check-val.json`` and
``experiments/20261205-wander-ctlw-dev/summary.json``. Writes ``<fig>.svg.json`` beside each.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CHECK = Path("experiments/20261205-wander-dev/twin-check-val.json")
DEV = Path("experiments/20261205-wander-ctlw-dev/summary.json")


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
    chk = json.loads((ROOT / CHECK).read_text())
    dev = json.loads((ROOT / DEV).read_text())
    colours = {"real": ESTIMATORS[1], "twin": ESTIMATORS[3], "wander": ESTIMATORS[0]}
    names = {"real": "real targets", "twin": "Annex B twins", "wander": "wander twins"}

    def plain(ax: object) -> None:
        from matplotlib.ticker import FuncFormatter, NullFormatter

        ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))  # type: ignore[attr-defined]
        ax.yaxis.set_minor_formatter(NullFormatter())  # type: ignore[attr-defined]

    def side(name: str, inputs: list[Path], note: str) -> None:
        doc = {
            "figure": f"{name}.svg",
            "script": "scripts/research/wander_charts.py",
            "inputs": {str(p): hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in inputs},
            "note": note,
            "git_commit": g.commit,
            "git_dirty": g.dirty,
        }
        (out / f"{name}.svg.json").write_text(json.dumps(doc, indent=1) + "\n")

    with plt.rc_context(STYLE):
        qs = chk["quantiles"]
        fig, ax = plt.subplots(figsize=(8, 3.6))
        x = np.arange(len(qs))
        for i, k in enumerate(("real", "twin", "wander")):
            v = np.maximum(np.array(chk[k]["stretch_range15"]), 0.05)
            ax.bar(x + (i - 1) * 0.27, v, 0.27, color=colours[k], label=names[k])
        ax.set_yscale("log")
        ax.set_xticks(x, [f"{int(q * 100)}th" for q in qs])
        ax.set_xlabel("quantile over 15-minute windows in quiet stretches")
        ax.set_ylabel("course range (degrees)")
        plain(ax)
        ax.legend(frameon=False, loc="upper left")
        fig.tight_layout()
        fig.savefig(out / "ranges.svg")
        plt.close(fig)
        side("ranges", [CHECK], "Spec 049's validation days (spent seed 382, stride 12). Annex "
             "B twins read 0 at every quantile; drawn at 0.05 so the log axis shows them.")  # fmt: skip

        rd = dev["reading"]
        ks = rd["systems"]
        fig, ax = plt.subplots(figsize=(8, 3.8))
        for i, k in enumerate(("real", "twin", "wander")):
            for j, s in enumerate(ks):
                r = rd[k][f"ctl / {s}"]["range"]
                xx = j + (i - 1) * 0.22
                lo, hi = r["interval"]
                ax.plot([xx, xx], [lo, hi], color=colours[k], lw=2)
                ax.scatter(xx, r["geometric_mean"], color=colours[k], s=30,
                           label=names[k] if j == 0 else None)  # fmt: skip
                ax.scatter(xx, r["median_ratio"], color=colours[k], marker="_", s=120)
        ax.axhline(1.0, color="black", lw=0.8, ls="--")
        ax.set_yscale("log")
        ax.set_xticks(range(len(ks)), [f"k = {s.split('-k')[1]}" for s in ks])
        ax.set_ylabel("ctl ÷ ctl-w, range\n(above 1: ctl-w better)")
        ax.set_yticks([0.2, 0.3, 0.5, 0.7, 1.0])
        plain(ax)
        ax.legend(frameon=False, loc="lower left")
        fig.tight_layout()
        fig.savefig(out / "ratios.svg")
        plt.close(fig)
        side("ratios", [DEV], "97 periods of spec 049's validation days. Dot: geometric mean; "
             "bar: 95% day-bootstrap interval; dash: median per-period ratio.")  # fmt: skip

        ex = dev["extra"]
        pairs = (("real", "twin", "real ÷ Annex B twin"), ("real", "wander", "real ÷ wander twin"),
                 ("wander", "twin", "wander twin ÷ Annex B twin"))  # fmt: skip
        fig, ax = plt.subplots(figsize=(9.5, 3.8))
        for i, (p, q, label) in enumerate(pairs):
            for j, quantity in enumerate(("range", "course", "speed")):
                r = ex[f"ctl {p}/{q} {quantity}"]
                xx = j + (i - 1) * 0.25
                lo, hi = r["interval"]
                c = ESTIMATORS[(1, 0, 2)[i]]
                ax.plot([xx, xx], [lo, hi], color=c, lw=2)
                ax.scatter(xx, r["geometric_mean"], color=c, s=30, label=label if j == 0 else None)
        ax.axhline(1.0, color="black", lw=0.8, ls="--")
        ax.set_yscale("log")
        ax.set_xticks(range(3), ["range", "course", "speed"])
        ax.set_ylabel("ratio of ctl's errors\n(above 1: first named harder)")
        ax.set_yticks([0.5, 1, 2, 4, 8])
        plain(ax)
        ax.legend(frameon=False, loc="upper left", bbox_to_anchor=(1.01, 1.0), fontsize=8)
        fig.tight_layout()
        fig.savefig(out / "kinds.svg")
        plt.close(fig)
        side("kinds", [DEV], "ctl (declared) on 97 periods of spec 049's validation days. Dot: "
             "geometric mean; bar: 95% day-bootstrap interval.")  # fmt: skip
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
