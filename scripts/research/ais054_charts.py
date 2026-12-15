"""Spec 054 (the overnight AIS model): two SVG charts from committed records only.

    PYTHONPATH=src python scripts/research/ais054_charts.py \
        --out-dir site/static/img/2026-12-14-ais-model

* ``trade.svg``: for each system, ctl ÷ system in range on real AIS targets (x) against
  ctl ÷ system on Annex B targets (y): range in the left panel, course in the right. Points:
  the large models' own tracks on the sealed sprint test (seed 401), and the small models'
  own tracks, arc read-outs and gates and the large models' gates on the re-test (seed 405).
  ais-smooth on the sprint test is shown as well. Above 1 on both axes is better than ctl on both.
* ``pilots.svg``: the retraining pilots on validation (seed 402): ctl ÷ the model's own track
  in range, course and speed on Annex B, and in range on real AIS, with 95% period-bootstrap
  intervals.

Writes ``<fig>.svg.json`` beside each.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TEST = Path("experiments/20261210-ais054-test/summary.json")
RETEST = Path("experiments/20261210-ais054-retest/readouts")
PILOTS = Path("experiments/20261212-ais054-ft-pilots/readouts")
Q = ("control_over_model", "control_over_model_course", "control_over_model_speed")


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

    def side(name: str, inputs: list[Path], note: str) -> None:
        files: list[Path] = []
        for p in inputs:
            files += (
                sorted(q.relative_to(ROOT) for q in (ROOT / p).rglob("*.json"))
                if (ROOT / p).is_dir()
                else [p]
            )
        doc = {
            "figure": f"{name}.svg",
            "script": "scripts/research/ais054_charts.py",
            "inputs": {str(p): hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in files},
            "note": note,
            "git_commit": g.commit,
            "git_dirty": g.dirty,
        }
        (out / f"{name}.svg.json").write_text(json.dumps(doc, indent=1) + "\n")

    from matplotlib.ticker import FixedLocator

    def plain(ax: object, x: bool = True) -> None:
        axes = (ax.xaxis, ax.yaxis) if x else (ax.yaxis,)  # type: ignore[attr-defined]
        for axis in axes:
            axis.set_major_locator(
                FixedLocator([0.25, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1, 1.2, 1.4, 1.6, 2])
            )
            axis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
            axis.set_minor_formatter(NullFormatter())

    def readout(base: Path, model: str, split: str) -> dict:
        f = next((ROOT / base / f"{model}-{split}").glob("arc-*.json"))
        return json.loads(f.read_text())[split]

    te = json.loads((ROOT / TEST).read_text())
    groups: list[tuple[str, str, list[tuple[float, float, float]]]] = []

    def add(label: str, colour: str, pts: list[tuple[float, float, float]]) -> None:
        groups.append((label, colour, pts))

    add(
        "large, own track (sprint test)",
        ESTIMATORS[1],
        [
            tuple(
                [te["real-test"][f"big-s{k}/pass4"][Q[0]]["ratio"]]
                + [te["man2"][f"big-s{k}/pass4"][q]["ratio"] for q in Q[:2]]
            )  # type: ignore[misc]
            for k in (1, 2, 3)
        ],
    )
    add(
        "ais-smooth (sprint test)",
        ESTIMATORS[3],
        [
            (
                te["real-test"]["ais-smooth"][Q[0]]["ratio"],
                *(te["man2"]["ais-smooth"][q]["ratio"] for q in Q[:2]),
            )
        ],
    )
    for label, model, sysname, col in (
        ("small, own track (re-test)", "ais-ctl-s{k}", "own", ESTIMATORS[0]),
        ("small, arc read-out (re-test)", "ais-ctl-s{k}", "arc-p0.3", ESTIMATORS[2]),
        ("small, gate (re-test)", "ais-ctl-s{k}", "gate-p0.3", ESTIMATORS[4]),
        ("large, gate (re-test)", "ais-big-s{k}", "gate-p0.3", ESTIMATORS[5]),
    ):
        pts = []
        for k in (1, 2, 3):
            m = model.format(k=k)
            r = readout(RETEST, m, "real-test")[sysname]
            b = readout(RETEST, m, "man2")[sysname]
            pts.append((r[Q[0]]["ratio"], b[Q[0]]["ratio"], b[Q[1]]["ratio"]))
        add(label, col, pts)

    with plt.rc_context(STYLE):
        fig, axes = plt.subplots(1, 2, figsize=(10, 4.4), sharex=True)
        for j, (ax, qname) in enumerate(zip(axes, ("range", "course"), strict=True)):
            ax.axhline(1.0, color="0.5", lw=0.8)
            ax.axvline(1.0, color="0.5", lw=0.8)
            for label, col, pts in groups:
                xs = [p[0] for p in pts]
                ys = [p[1 + j] for p in pts]
                ax.scatter(xs, ys, s=28, color=col, label=label, zorder=3)
            ax.set_xscale("log")
            ax.set_yscale("log")
            ax.set_xlabel("ctl ÷ system, real AIS targets, range")
            ax.set_ylabel(f"ctl ÷ system, Annex B targets, {qname}")
            ax.set_title(f"Annex B {qname}", fontsize=10)
            plain(ax)
        axes[1].legend(frameon=False, fontsize=7.5, loc="lower left")
        fig.tight_layout()
        fig.savefig(out / "trade.svg")
        plt.close(fig)
    side(
        "trade",
        [TEST, RETEST],
        "Geometric means of paired per-period ratios (above 1: better than ctl). Sprint test: "
        "seed 401, 180 real and 182 Annex B periods. Re-test: seed 405, spec 052 pool test days, "
        "180 real and 181 Annex B periods. One point per training seed.",
    )

    models = ("ais-ctl-s1", "ft-mse", "ft-msevel", "ft-simhalf")
    labels = ("before (ais-ctl s1)", "loss β 1", "β 1, velocity ×3", "half simulated")
    cols = ("Annex B range", "Annex B course", "Annex B speed", "real AIS range")
    with plt.rc_context(STYLE):
        fig, ax = plt.subplots(figsize=(9, 3.8))
        ax.axhline(1.0, color="0.5", lw=0.8)
        for i, (m, lab) in enumerate(zip(models, labels, strict=True)):
            vals = []
            for split, q in (("man2", Q[0]), ("man2", Q[1]), ("man2", Q[2]), ("real-val", Q[0])):
                vals.append(readout(PILOTS, m, split)["own"][q])
            x = np.arange(len(cols)) + (i - 1.5) * 0.18
            gm = np.array([v["ratio"] for v in vals])
            lo = np.array([v["lo"] for v in vals])
            hi = np.array([v["hi"] for v in vals])
            ax.errorbar(
                x,
                gm,
                yerr=[gm - lo, hi - gm],
                fmt="o",
                ms=4,
                capsize=2,
                color=ESTIMATORS[i],
                label=lab,
            )
        ax.set_yscale("log")
        ax.set_xticks(np.arange(len(cols)), cols)
        ax.set_ylabel("ctl ÷ model's own track")
        plain(ax, x=False)
        ax.legend(frameon=False, ncol=4, fontsize=8, loc="upper left")
        fig.tight_layout()
        fig.savefig(out / "pilots.svg")
        plt.close(fig)
    side(
        "pilots",
        [PILOTS],
        "Validation record of spec 054 (seed 402, spent): 60 Annex B and 160 real periods. Each "
        "pilot is 6,000 updates fine-tuned from ais-ctl s1 on stream 406. 95% period-bootstrap "
        "intervals.",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
