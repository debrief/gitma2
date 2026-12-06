"""Spec 049's registered readings (T013): R1 to R4 and the soundness check S1, from a
`timelate.yml` run of `configs/timelate/tl-r-a.json` (runner run5) on real periods and their
twins. Units are periods, paired by ordinal; intervals bootstrap over source days (a day's
periods share its traffic). Range first; course and speed beside; by thirds of the bound.

Decision record: ``experiments/20261204-real-decision/``.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np

DECLARED = "ctl-d1-q0.01"
S1_BAND = (0.8, 1.6)
R1_LINE = 1.5
R1_STANDS_IN = 1.25
MATCH_S = 120.0
BOOT = 4000
QUANTITIES = ("range", "course", "speed")


class _Z(dict):  # type: ignore[type-arg]
    """A dict of arrays read like an ``np.load`` result (``.files``)."""

    @property
    def files(self) -> list[str]:
        return list(self)


def period_medians(z: Any) -> tuple[np.ndarray, dict[str, np.ndarray], np.ndarray]:
    """Per-period median absolute error [n, 3] for every system, and the median range bound."""
    per = z["period"]
    ids = np.unique(per)
    rows = [per == i for i in ids]
    med = {}
    for k in z.files:
        if k.startswith("err_"):
            e = np.abs(z[k][:, :3].astype(np.float64))
            med[k[4:]] = np.array([np.nanmedian(e[r], axis=0) for r in rows])
    b = z["bound"][:, 0].astype(np.float64)
    bound = np.array([np.nanmedian(b[r]) for r in rows])
    return ids, med, bound


def efficiency(z: Any, system: str) -> np.ndarray:
    """Per-period range efficiency: median(|e| / bound) / 0.6745 over the period's rows."""
    per = z["period"]
    e = np.abs(z[f"err_{system}"][:, 0].astype(np.float64))
    b = z["bound"][:, 0].astype(np.float64)
    q = e / b
    return np.array([np.nanmedian(q[per == i]) / 0.6745 for i in np.unique(per)])


def ratio(a: np.ndarray, b: np.ndarray, days: np.ndarray, seed: int = 49) -> dict[str, Any]:
    """a ÷ b per unit: geometric mean with a day-clustered bootstrap, median, shares, trims."""
    ok = np.isfinite(a) & np.isfinite(b) & (a > 0) & (b > 0)
    lg, dy = np.log(a[ok] / b[ok]), days[ok]
    if lg.size == 0:
        return {"n": 0}
    groups = [lg[dy == d] for d in np.unique(dy)]
    rng = np.random.default_rng(seed)
    boot = np.empty(BOOT)
    for i in range(BOOT):
        pick = rng.integers(0, len(groups), len(groups))
        boot[i] = np.concatenate([groups[j] for j in pick]).mean()
    s = np.sort(lg)
    cut = int(0.1 * s.size)
    trimmed = s[cut : s.size - cut] if s.size - 2 * cut > 0 else s
    return {
        "n": int(lg.size),
        "days": len(groups),
        "geometric_mean": float(np.exp(lg.mean())),
        "interval": [
            float(np.exp(np.quantile(boot, 0.025))),
            float(np.exp(np.quantile(boot, 0.975))),
        ],
        "median_ratio": float(np.exp(np.median(lg))),
        "share_better": float(np.mean(lg > 0)),
        "share_2x_better": float(np.mean(lg > np.log(2))),
        "share_2x_worse": float(np.mean(lg < -np.log(2))),
        "trim_both_10pct": float(np.exp(trimmed.mean())),
    }


def full_reading(
    a: np.ndarray, b: np.ndarray, days: np.ndarray, bound: np.ndarray
) -> dict[str, Any]:
    """Range, course and speed, and range by thirds of the (real period's) range bound."""
    out: dict[str, Any] = {q: ratio(a[:, i], b[:, i], days) for i, q in enumerate(QUANTITIES)}
    ok = np.isfinite(bound)
    edges = np.quantile(bound[ok], [1 / 3, 2 / 3]) if ok.sum() >= 3 else [np.inf, np.inf]
    third = np.where(~ok, -1, np.digitize(bound, edges))
    out["range_by_bound_third"] = {
        name: ratio(a[third == t, 0], b[third == t, 0], days[third == t])
        for t, name in enumerate(("tight", "middle", "loose"))
    }
    out["bound_third_edges"] = [float(x) for x in edges]
    return out


def manoeuvre_counts(recs: list[dict[str, Any]], system: str) -> dict[str, Any]:
    """Against the period's table: found (a declared span starting within 120 s of a true
    start, one to one), missed and false; on periods with no true manoeuvre, the share where
    the system declares one."""
    found = missed = false = 0
    quiet = quiet_any = 0
    for r in recs:
        true = [s[0] for s in r["true"]]
        decl = [s[0] for s in r["histories"].get(system, {}).get("spans", [])]
        used: set[int] = set()
        for t in true:
            best = None
            for j, d in enumerate(decl):
                if (
                    j not in used
                    and abs(d - t) <= MATCH_S
                    and (best is None or abs(d - t) < abs(decl[best] - t))
                ):
                    best = j
            if best is None:
                missed += 1
            else:
                used.add(best)
                found += 1
        false += len(decl) - len(used)
        if not true:
            quiet += 1
            quiet_any += int(bool(decl))
    n = len(recs)
    return {
        "periods": n,
        "true": found + missed,
        "found": found,
        "missed": missed,
        "false": false,
        "false_per_period": false / n if n else None,
        "missed_share": missed / (found + missed) if found + missed else None,
        "quiet_periods": quiet,
        "quiet_declares_any": quiet_any / quiet if quiet else None,
    }


def recommend(r1: dict[str, Any], r2: dict[str, Any], r3: dict[str, Any]) -> dict[str, str]:
    """The registered logic (decision record, written before validation)."""
    lo1, hi1 = r1["interval"]
    if lo1 > R1_LINE:
        sim = (
            "simulation does not stand in for real targets: stop the identification line on "
            "Annex B simulation alone; judge further time-late design on real-track periods"
        )
    elif hi1 < R1_STANDS_IN:
        sim = "simulation stands in for real targets at this accuracy: keep the line"
    else:
        sim = "between: real targets cost more than the twins, not shown to cost over 1.5"
    lead = (
        "ctl stays the standing system on real targets"
        if r2["interval"][0] > 1.0
        else "ctl's lead over C'' is not shown on real targets"
    )
    prior = (
        "adopt the prior fitted to real development tracks for real targets"
        if r3["interval"][0] > 1.0
        else "keep Annex B's prior: a re-fitted prior's gain is not shown"
    )
    return {"R1": sim, "R2": lead, "R3": prior}


def days_of(
    split: str, n: int, stride: int, root: Path = Path("."), source: str = "049"
) -> np.ndarray:
    from .split import track_periods

    tp = dict(track_periods(split, 0, n, root, stride, source))
    return np.array([tp[k].key.split("/")[0] for k in range(n)])


def study(
    run_dir: Path, plan: dict[str, Any], suffix: str, root: Path = Path(".")
) -> dict[str, Any]:
    from .split import MAX_DERIVED

    zr = dict(np.load(run_dir / f"real-{suffix}.errors.npz"))
    zt = dict(np.load(run_dir / f"twin-{suffix}.errors.npz"))
    recs_r = json.loads((run_dir / f"real-{suffix}.periods.json").read_text())
    recs_t = json.loads((run_dir / f"twin-{suffix}.periods.json").read_text())
    # addendum 1: periods with more derived manoeuvres than the search may declare are left out
    # (a run made before the rule solved some of them)
    out_ord = {r["ordinal"] for r in recs_r if len(r["true"]) > MAX_DERIVED}
    have_r = {r["ordinal"] for r in recs_r}
    have_t = {r["ordinal"] for r in recs_t}
    keep_ord = (have_r & have_t) - out_ord
    recs_r = [r for r in recs_r if r["ordinal"] in keep_ord]
    recs_t = [r for r in recs_t if r["ordinal"] in keep_ord]
    for z in (zr, zt):
        k = np.isin(z["period"], sorted(keep_ord))
        for key in list(z):
            if z[key].shape[:1] == k.shape:
                z[key] = z[key][k]
    ir, R, bound = period_medians(_Z(zr))
    it, T, _ = period_medians(_Z(zt))
    if not np.array_equal(ir, it):
        raise ValueError("real and twin periods differ")
    blk = plan["splits"][f"real-{suffix}"]["real"]
    days = days_of(blk["split"], int(ir.max()) + 1, int(blk.get("stride", 1)), root)[ir]
    s1 = float(np.nanmedian(efficiency(_Z(zt), "ref-full")))
    out: dict[str, Any] = {
        "periods": int(ir.size),
        "left_out_over_max_derived": sorted(int(o) for o in out_ord),
        "unpaired": sorted(int(o) for o in (have_r ^ have_t)),
        "days": int(np.unique(days).size),
        "S1": {"value": s1, "band": list(S1_BAND), "passes": S1_BAND[0] <= s1 <= S1_BAND[1]},
        "S1_real_reported": float(np.nanmedian(efficiency(_Z(zr), "ref-full"))),
        "R1": full_reading(R[DECLARED], T[DECLARED], days, bound),
        "R2": full_reading(R["c2"], R[DECLARED], days, bound),
        "R3": full_reading(R[DECLARED], R["true"], days, bound),
        "beside": {
            f"{a} / {b} ({k})": ratio(M[a][:, 0], M[b][:, 0], days)
            for k, M in (("real", R), ("twin", T))
            for a, b in (
                ("c2", DECLARED) if k == "twin" else ("search3", DECLARED),
                (DECLARED, "ref-full"),
                ("imm", DECLARED),
                ("ekf", DECLARED),
                ("one-leg", DECLARED),
            )
            if a in M and b in M
        },
        "R4": {
            f"{s} ({k})": manoeuvre_counts(recs, s)
            for k, recs in (("real", recs_r), ("twin", recs_t))
            for s in (DECLARED, "c2", "true")
        },
        "median_error": {
            k: {s: float(np.nanmedian(M[s][:, 0])) for s in sorted(M)}
            for k, M in (("real", R), ("twin", T))
        },
    }
    out["recommendation"] = recommend(out["R1"]["range"], out["R2"]["range"], out["R3"]["range"])
    return out


def main() -> None:
    import argparse

    p = argparse.ArgumentParser(description="Spec 049's registered readings")
    p.add_argument("run_dir", type=Path)
    p.add_argument("--suffix", required=True, help="val or test")
    p.add_argument("--plan", type=Path, default=Path("configs/timelate/tl-r-a.json"))
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    res = study(a.run_dir, json.loads(a.plan.read_text()), a.suffix)
    a.out.write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps({k: res[k] for k in ("periods", "days", "S1", "recommendation")}, indent=1))


if __name__ == "__main__":
    main()
