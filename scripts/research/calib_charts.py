"""Spec 052 calibration: two SVG charts from committed records only.

    PYTHONPATH=src python scripts/research/calib_charts.py \
        --out-dir site/static/img/2026-12-07-wander-calibration

* ``steps.svg``: real ÷ twin in range, for each system, across the calibration steps on spec
  049's spent validation days (Annex B twin, v2 wander, v3 wander, fitted plan alone, fitted
  plan with v3 wander), with the test reading on the fresh pool. The registered band is shaded.
* ``ranges.svg``: course range over 15-minute windows in quiet stretches, by quantile, for real
  targets and wander twins with the v2 bank and the v3 bank (fitted plan), on development days.

Writes ``<fig>.svg.json`` beside each.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEV1 = Path("experiments/20261206-wander-calib/dev-run.json")
DEV2 = Path("experiments/20261206-wander-calib/dev-run2.json")
TEST = Path("experiments/20261207-wander-calib-test/summary.json")
RNG = Path("experiments/20261206-wander-calib/dev-fitted.json")
SYS = (
    ("ctl-d1-q0.01", "T1", "ctl"),
    ("c2", "T2", "C″"),
    ("imm", "T3", "IMM"),
    ("ekf", "T4", "EKF"),
)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out-dir", required=True)
    a = ap.parse_args(argv)

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    from matplotlib.ticker import FuncFormatter, NullFormatter

    from tma2.data.provenance import read_git_provenance
    from tma2.report.plots import ESTIMATORS, STYLE

    g = read_git_provenance()
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    d1 = json.loads((ROOT / DEV1).read_text())["ratios"]
    d2 = json.loads((ROOT / DEV2).read_text())["ratios"]
    te = json.loads((ROOT / TEST).read_text())
    rg = json.loads((ROOT / RNG).read_text())

    def side(name: str, inputs: list[Path], note: str) -> None:
        doc = {
            "figure": f"{name}.svg",
            "script": "scripts/research/calib_charts.py",
            "inputs": {str(p): hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in inputs},
            "note": note,
            "git_commit": g.commit,
            "git_dirty": g.dirty,
        }
        (out / f"{name}.svg.json").write_text(json.dumps(doc, indent=1) + "\n")

    def plain(ax: object) -> None:
        ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))  # type: ignore[attr-defined]
        ax.yaxis.set_minor_formatter(NullFormatter())  # type: ignore[attr-defined]

    steps = [
        ("Annex B twin", lambda s: d1[f"{s} real/twin range"]),
        ("v2 wander", lambda s: d1[f"{s} real/wander range"]),
        ("v3 wander", lambda s: d1[f"{s} real/wander3 range"]),
        ("fitted plan", lambda s: d2[f"{s} real/fitted range"]),
        ("fitted + v3", lambda s: d2[f"{s} real/fitted3 range"]),
    ]
    with plt.rc_context(STYLE):
        fig, ax = plt.subplots(figsize=(9, 4.0))
        n = len(steps) + 1
        ax.axhspan(1 / 1.5, 1.5, color="0.9", zorder=0)
        ax.axhline(1.0, color="0.5", lw=0.8, zorder=1)
        for j, (s, t, label) in enumerate(SYS):
            col = ESTIMATORS[j]
            xs = np.arange(n) + (j - 1.5) * 0.16
            vals = [f(s) for _, f in steps] + [te[t]["range"]]
            gm = [v["geometric_mean"] for v in vals]
            lo = [v["interval"][0] for v in vals]
            hi = [v["interval"][1] for v in vals]
            ax.errorbar(
                xs,
                gm,
                yerr=[np.subtract(gm, lo), np.subtract(hi, gm)],
                fmt="o",
                color=col,
                ms=4,
                capsize=2,
                label=label,
            )
        ax.axvline(n - 1.5, color="0.5", lw=0.8, ls=":")
        ax.set_yscale("log")
        ax.set_xticks(np.arange(n), [lbl for lbl, _ in steps] + ["fitted + v3\n(test, fresh pool)"])
        ax.set_ylabel("real ÷ twin, range error")
        plain(ax)
        ax.legend(frameon=False, ncol=4, loc="upper right")
        fig.tight_layout()
        fig.savefig(out / "steps.svg")
        plt.close(fig)
    side(
        "steps",
        [DEV1, DEV2, TEST],
        "Geometric mean of per-period ratios with 95% day-bootstrap interval. Five development "
        "steps on spec 049's validation days (spent seed 382, 97 periods); the last column is the "
        "registered test on the fresh pool (seed 397, 577 periods). Shaded: the band [1/1.5, 1.5].",
    )

    with plt.rc_context(STYLE):
        qs = rg["quantiles"]
        fig, ax = plt.subplots(figsize=(8, 3.6))
        x = np.arange(len(qs))
        rows = [
            ("real targets", rg["real"]["range15"], ESTIMATORS[1]),
            ("wander twin, v2 bank", rg["candidates"]["pad0"]["range15"], ESTIMATORS[3]),
            ("wander twin, v3 bank", rg["candidates"]["v3"]["range15"], ESTIMATORS[0]),
        ]
        for i, (lab, v, col) in enumerate(rows):
            ax.bar(x + (i - 1) * 0.27, np.maximum(v, 0.05), 0.27, color=col, label=lab)
        ax.set_yscale("log")
        ax.set_xticks(x, [f"{int(q * 100)}th" for q in qs])
        ax.set_xlabel("quantile over 15-minute windows in quiet stretches")
        ax.set_ylabel("course range (degrees)")
        plain(ax)
        ax.legend(frameon=False, loc="upper left")
        fig.tight_layout()
        fig.savefig(out / "ranges.svg")
        plt.close(fig)
    side(
        "ranges",
        [RNG],
        "Development days (spent seed 348), twins with the fitted manoeuvre plan; built by "
        "scripts/research/wander_calib.py.",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
