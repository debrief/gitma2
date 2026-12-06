"""Spec 049 slides: three SVG charts from the test record and its run's arrays.

    uv run python scripts/research/real_charts.py --out-dir site/static/img/2026-12-05-real-tracks

* ``real-vs-twin.svg``: each system's error on real tracks ÷ on their twins (geometric mean of
  per-period ratios, range): `ctl` is the only one that does worse on real tracks.
* ``r1-by-kind.svg``: per-period `ctl` real ÷ twin, for real periods with and without a derived
  manoeuvre.
* ``track.svg``: one test engagement (ordinal 0): ownship, the real target and its twin.

Inputs: the results branch ``results/timelate-r-a-test2-47440102736`` (read with ``git show``)
and the committed raw AIS subset. Writes ``<fig>.svg.json`` beside each.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import subprocess
from pathlib import Path

import numpy as np

BRANCH = "origin/results/timelate-r-a-test2-47440102736"
RUN = "experiments/timelate-runs/r-a-test2-47440102736"
DECL = "ctl-d1-q0.01"


def _blob(name: str) -> bytes:
    return subprocess.run(
        ["git", "show", f"{BRANCH}:{RUN}/{name}"], check=True, capture_output=True
    ).stdout


def _medians(raw: bytes) -> tuple[np.ndarray, dict[str, np.ndarray]]:
    z = np.load(io.BytesIO(raw))
    per = z["period"]
    ids = np.unique(per)
    out = {}
    for k in z.files:
        if k.startswith("err_"):
            e = np.abs(z[k][:, 0].astype(np.float64))
            out[k[4:]] = np.array([np.nanmedian(e[per == i]) for i in ids])
    return ids, out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out-dir", required=True)
    a = ap.parse_args(argv)

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    from tma2.data.provenance import read_git_provenance
    from tma2.report.plots import ESTIMATORS, OWNSHIP, TARGET

    g = read_git_provenance()
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    blobs = {
        n: _blob(n)
        for n in ("real-test.errors.npz", "twin-test.errors.npz", "real-test.periods.json")
    }
    digests = {f"{BRANCH}:{n}": hashlib.sha256(b).hexdigest() for n, b in blobs.items()}

    def side(name: str, note: str) -> None:
        doc = {"figure": f"{name}.svg", "script": "scripts/research/real_charts.py",
               "inputs": digests, "note": note, "git_commit": g.commit, "git_dirty": g.dirty}  # fmt: skip
        (out / f"{name}.svg.json").write_text(json.dumps(doc, indent=1) + "\n")

    ir, R = _medians(blobs["real-test.errors.npz"])
    it, T = _medians(blobs["twin-test.errors.npz"])
    assert np.array_equal(ir, it)
    plt.rcParams.update({"font.size": 10, "svg.hashsalt": "spec049", "svg.fonttype": "none"})

    # 1. real ÷ twin by system
    systems = ((DECL, "ctl (standing)"), ("true", "search, own prior"), ("c2", "C″"),
               ("imm", "IMM"), ("ekf", "EKF"), ("one-leg", "one leg"))  # fmt: skip
    vals = []
    for k, _ in systems:
        lg = np.log(R[k] / T[k])
        vals.append(float(np.exp(np.nanmean(lg[np.isfinite(lg)]))))
    fig, ax = plt.subplots(figsize=(6.4, 3.2))
    y = np.arange(len(systems))
    cols = [ESTIMATORS[0] if v > 1 else ESTIMATORS[3] for v in vals]
    ax.barh(y, np.log2(vals), color=cols)
    ax.axvline(0, color="black", lw=0.8)
    ax.set_yticks(y, [s for _, s in systems])
    ax.invert_yaxis()
    ticks = [1 / 16, 1 / 4, 1, 4]
    ax.set_xticks(np.log2(ticks), ["1/16", "1/4", "1", "4"])
    for i, v in enumerate(vals):
        ax.text(np.log2(v) + (0.15 if v > 1 else -0.15), i, f"{v:.2f}", va="center",
                ha="left" if v > 1 else "right", fontsize=9)  # fmt: skip
    ax.set_xlim(-5.5, 2.5)
    ax.set_xlabel("range error on real tracks ÷ on their twins (geometric mean, 395 periods)")
    fig.tight_layout()
    fig.savefig(out / "real-vs-twin.svg")
    plt.close(fig)
    side("real-vs-twin", "per-period median relative range error; real ÷ twin by ordinal")

    # 2. R1 by kind of real period
    recs = json.loads(blobs["real-test.periods.json"])
    nder = {r["ordinal"]: len(r["true"]) for r in recs}
    quiet = np.array([nder[int(i)] == 0 for i in ir])
    lg = np.log2(R[DECL] / T[DECL])
    fig, ax = plt.subplots(figsize=(6.4, 3.0))
    bins = np.linspace(-5, 7, 37)
    ax.hist(
        lg[quiet],
        bins=bins,
        alpha=0.7,
        color=ESTIMATORS[3],
        label=f"no derived manoeuvre ({quiet.sum()})",
    )
    ax.hist(
        lg[~quiet],
        bins=bins,
        alpha=0.7,
        color=ESTIMATORS[1],
        label=f"one or more ({(~quiet).sum()})",
    )
    ax.axvline(0, color="black", lw=0.8)
    ax.axvline(np.log2(1.5), color="black", lw=0.8, ls=":")
    ax.set_xticks([-4, -2, 0, 2, 4, 6], ["1/16", "1/4", "1", "4", "16", "64"])
    ax.set_xlabel("ctl's range error, real ÷ twin, per period (dotted: the line, 1.5)")
    ax.set_ylabel("periods")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(out / "r1-by-kind.svg")
    plt.close(fig)
    side(
        "r1-by-kind",
        "ordinals with zero derived manoeuvres on the real side are 'no derived manoeuvre'",
    )

    # 3. one engagement
    from tma2.real import engage, split

    cfg = json.loads(Path("configs/real/engage-test.json").read_text())
    rr = json.loads(Path("configs/timelate/tl-ranges.json").read_text())
    (k, tp), *_ = split.track_periods("test", 0, 1, stride=9)
    real, twin = engage.engage(tp, k, int(cfg["seed"]), cfg, rr)
    fig, ax = plt.subplots(figsize=(5.2, 5.0))
    km = 1e-3
    ax.plot(
        real.own[:, 1] * km, real.own[:, 2] * km, color=OWNSHIP, lw=1.6, label="ownship (real case)"
    )
    ax.plot(
        twin.own[:, 1] * km,
        twin.own[:, 2] * km,
        color=OWNSHIP,
        lw=1.0,
        ls="--",
        label="ownship (twin)",
    )
    ax.plot(
        real.tgt[:, 1] * km, real.tgt[:, 2] * km, color=TARGET, lw=1.8, label="real target (AIS)"
    )
    ax.plot(
        twin.tgt[:, 1] * km,
        twin.tgt[:, 2] * km,
        color=TARGET,
        lw=1.0,
        ls="--",
        label="Annex B twin",
    )
    ax.plot(real.tgt[0, 1] * km, real.tgt[0, 2] * km, "o", color=TARGET)
    ax.set_aspect("equal")
    ax.set_xlabel("east (km)")
    ax.set_ylabel("north (km)")
    ax.legend(frameon=False, fontsize=8, loc="best")
    fig.tight_layout()
    fig.savefig(out / "track.svg")
    plt.close(fig)
    side(
        "track", f"test engagement ordinal {k}, seed {cfg['seed']}; two hours; the dot is the start"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
