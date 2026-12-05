"""Spec 049 T011: development readings from a `timelate.yml` run on real periods and their
twins (paired by ordinal). Per-period median relative range error; geometric-mean ratio with a
period bootstrap (development only: the registered study bootstraps over source days), the
median ratio, and the shares twice as good and twice as bad.

    uv run python scripts/research/real_dev_run.py <run dir> <out.json>
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import numpy as np

DECLARED = "ctl-d1-q0.01"


def medians(d: Path, split: str) -> tuple[np.ndarray, dict[str, np.ndarray]]:
    z = np.load(d / f"{split}.errors.npz")
    per = z["period"]
    ids = np.unique(per)
    out = {}
    for k in z.files:
        if k.startswith("err_"):
            e = np.abs(z[k][:, 0].astype(np.float64))
            out[k[4:]] = np.array([np.nanmedian(e[per == i]) for i in ids])
    return ids, out


def ratio(a: np.ndarray, b: np.ndarray, rng: np.random.Generator) -> dict[str, Any]:
    ok = np.isfinite(a) & np.isfinite(b) & (a > 0) & (b > 0)
    lg = np.log(a[ok] / b[ok])
    bs = np.exp([rng.choice(lg, len(lg)).mean() for _ in range(4000)])
    return {
        "n": int(ok.sum()),
        "geometric_mean": float(np.exp(lg.mean())),
        "interval": [float(np.quantile(bs, 0.025)), float(np.quantile(bs, 0.975))],
        "median_ratio": float(np.exp(np.median(lg))),
        "share_over_2": float(np.mean(lg > np.log(2))),
        "share_under_half": float(np.mean(lg < -np.log(2))),
    }


def main() -> None:
    d, out = Path(sys.argv[1]), Path(sys.argv[2])
    rng = np.random.default_rng(49)
    ir, R = medians(d, "real-dev")
    it, T = medians(d, "twin-dev")
    assert np.array_equal(ir, it)
    pr = json.loads((d / "real-dev.periods.json").read_text())
    pt = json.loads((d / "twin-dev.periods.json").read_text())
    nt = np.array([len(x["true"]) for x in pr])
    res: dict[str, Any] = {
        "periods": int(len(ir)),
        "median_period_range": {
            k: {"real": float(np.nanmedian(R[k])), "twin": float(np.nanmedian(T[k]))}
            for k in sorted(R)
        },
        "R1_real_over_twin": ratio(R[DECLARED], T[DECLARED], rng),
        "R2_c2_over_ctl": {
            "real": ratio(R["c2"], R[DECLARED], rng),
            "twin": ratio(T["c2"], T[DECLARED], rng),
        },
        "search3_over_ctl": {
            "real": ratio(R["search3"], R[DECLARED], rng),
            "twin": ratio(T["search3"], T[DECLARED], rng),
        },
        "ctl_over_history_map": {
            "real": ratio(R[DECLARED], R["history-map"], rng),
            "twin": ratio(T[DECLARED], T["history-map"], rng),
        },
        "extra": {
            f"{a}_over_{b}": {
                "real": ratio(R[a], R[b], rng),
                "twin": ratio(T[a], T[b], rng),
            }
            for a, b in (
                (DECLARED, "true"),
                ("imm", DECLARED),
                ("ekf", DECLARED),
                (DECLARED, "ref-full"),
            )
            if a in R and b in R
        },
        "by_derived_manoeuvres": {},
        "declared_counts": {},
    }
    for lab, m in (("quiet", nt == 0), ("manoeuvring", nt > 0)):
        res["by_derived_manoeuvres"][lab] = {
            "periods": int(m.sum()),
            "R1": ratio(R[DECLARED][m], T[DECLARED][m], rng),
            "R2_real": ratio(R["c2"][m], R[DECLARED][m], rng),
        }
        if "true" in R:
            res["by_derived_manoeuvres"][lab]["R3_real"] = ratio(R[DECLARED][m], R["true"][m], rng)
    for lab, pp in (("real", pr), ("twin", pt)):
        t = np.array([len(x["true"]) for x in pp])
        dc = np.array([len(x["histories"].get(DECLARED, {}).get("spans", [])) for x in pp])
        c2 = np.array([len(x["histories"]["c2"]["spans"]) for x in pp])
        q = t == 0
        res["declared_counts"][lab] = {
            "true_mean": float(t.mean()),
            "ctl_declared_mean": float(dc.mean()),
            "c2_declared_mean": float(c2.mean()),
            "quiet_periods": int(q.sum()),
            "quiet_ctl_declares_any": float(np.mean(dc[q] > 0)) if q.any() else None,
        }
    out.write_text(json.dumps(res, indent=1) + "\n")


if __name__ == "__main__":
    main()
