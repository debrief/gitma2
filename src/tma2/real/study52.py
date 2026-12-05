"""Spec 052's registered readings: W1 to W5 and the soundness check S1, from a run of runner
run11 on real periods of the fresh pool (``selection-052``), their Annex B twins and their
wander twins. Units are periods, paired by ordinal across the three kinds; intervals bootstrap
over source days. Range first; course and speed beside; by thirds of the real bound. Built on
spec 049's ``real.study`` (ratios, thirds, manoeuvre counts).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np

from .study import _Z, efficiency, full_reading, manoeuvre_counts, period_medians, ratio

CTL = "ctl-d1-q0.01"
KINDS = ("real", "twin", "wander")
S1_BAND = (0.8, 1.6)
S1_REFERENCE = "history-fixed"  # run4's true-history reference (spec 015), times held
W3_BAND = (1 / 1.5, 1.5)


def days_of(split: str, n: int, stride: int, source: str, root: Path = Path(".")) -> np.ndarray:
    from .split import track_periods

    tp = dict(track_periods(split, 0, n, root, stride, source))
    return np.array([tp[k].key.split("/")[0] for k in range(n)])


def _keep(z: dict[str, Any], recs: list[dict[str, Any]], ords: set[int]) -> None:
    k = np.isin(z["period"], sorted(ords))
    for key in list(z):
        if z[key].shape[:1] == k.shape:
            z[key] = z[key][k]
    recs[:] = [r for r in recs if r["ordinal"] in ords]


def decide(w1: dict[str, Any], w2: dict[str, Any], w3: dict[str, Any]) -> dict[str, str]:
    """The registered logic (spec 052, FR-007)."""
    gain = w1["range"]["interval"][0] > 1.0
    harm = any(w2[q]["interval"][1] < 1.0 for q in ("range", "course", "speed"))
    if gain and not harm:
        out = "ctl-w replaces ctl as the standing time-late system"
    elif gain:
        out = "a trade: ctl-w gains on real tracks and harms on Annex B targets; ctl stays"
    else:
        out = "ctl-w's gain on real tracks is not shown; ctl stays"
    lo, hi = w3["range"]["interval"]
    twin = (
        "the wander twin stands in for real targets: score later simulation studies on it"
        if W3_BAND[0] < lo and hi < W3_BAND[1]
        else "the wander twin is not shown to stand in for real targets"
    )
    return {"W1_W2": out, "W3": twin}


def study(
    run_dir: Path, plan: dict[str, Any], suffix: str, system: str, root: Path = Path(".")
) -> dict[str, Any]:
    from .split import MAX_DERIVED

    data = {}
    for k in KINDS:
        z = dict(np.load(run_dir / f"{k}-{suffix}.errors.npz"))
        recs = json.loads((run_dir / f"{k}-{suffix}.periods.json").read_text())
        data[k] = (z, recs)
    real_true = {r["ordinal"]: len(r["true"]) for r in data["real"][1]}
    have = [{r["ordinal"] for r in data[k][1]} for k in KINDS]
    ords = {o for o in set.intersection(*have) if real_true[o] <= MAX_DERIVED}
    unpaired = sorted(set.union(*have) - set.intersection(*have))
    for k in KINDS:
        _keep(*data[k], ords)
    M: dict[str, dict[str, np.ndarray]] = {}
    ids = None
    bound = np.empty(0)
    for k in KINDS:
        i, M[k], b = period_medians(_Z(data[k][0]))
        if ids is None:
            ids, bound = i, b
        elif not np.array_equal(ids, i):
            raise ValueError(f"{k} periods differ from real")
    assert ids is not None
    blk = plan["splits"][f"real-{suffix}"]["real"]
    days = days_of(
        blk["split"], int(ids.max()) + 1, int(blk.get("stride", 1)), blk.get("source", "049"), root
    )[ids]
    R, T, W = M["real"], M["twin"], M["wander"]
    s1 = float(np.nanmedian(efficiency(_Z(data["wander"][0]), S1_REFERENCE)))
    quiet = [r for r in data["real"][1] if real_true[r["ordinal"]] == 0]
    out: dict[str, Any] = {
        "system": system,
        "periods": int(ids.size),
        "days": int(np.unique(days).size),
        "unpaired": unpaired,
        "left_out_over_max_derived": sorted(
            o for o in set.intersection(*have) if real_true[o] > MAX_DERIVED
        ),
        "S1": {
            "reference": S1_REFERENCE,
            "value": s1,
            "band": list(S1_BAND),
            "passes": S1_BAND[0] <= s1 <= S1_BAND[1],
        },
        "W1": full_reading(R[CTL], R[system], days, bound),
        "W2": full_reading(T[CTL], T[system], days, bound),
        "W3": full_reading(R[system], W[system], days, bound),
        "W4": {
            "ctl real / wander twin": full_reading(R[CTL], W[CTL], days, bound),
            "ctl real / Annex B twin (R1 on these periods)": full_reading(
                R[CTL], T[CTL], days, bound
            ),
        },
        "W5": {
            "quiet_real_periods": len(quiet),
            "declared_per_quiet_period": {
                s: float(np.mean([len(r["histories"].get(s, {}).get("spans", [])) for r in quiet]))
                if quiet
                else None
                for s in (CTL, system)
            },
            "counts": {
                f"{s} ({k})": manoeuvre_counts(data[k][1], s) for k in KINDS for s in (CTL, system)
            },
        },
        "beside": {
            f"{a} / {b} ({k})": ratio(M[k][a][:, 0], M[k][b][:, 0], days)
            for k in KINDS
            for a, b in (("c2", system), ("imm", system), ("ekf", system), (system, S1_REFERENCE))
            if a in M[k] and b in M[k]
        },
        "median_error": {
            k: {s: float(np.nanmedian(M[k][s][:, 0])) for s in sorted(M[k])} for k in KINDS
        },
    }
    out["decision"] = decide(out["W1"], out["W2"], out["W3"])
    return out


def main() -> None:
    import argparse

    p = argparse.ArgumentParser(description="Spec 052's registered readings")
    p.add_argument("run_dir", type=Path)
    p.add_argument("--suffix", required=True, help="val or test")
    p.add_argument("--plan", type=Path, required=True)
    p.add_argument("--system", required=True, help="the registered ctl-w-k<K>")
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    res = study(a.run_dir, json.loads(a.plan.read_text()), a.suffix, a.system)
    a.out.write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps({k: res[k] for k in ("periods", "days", "S1", "decision")}, indent=1))


if __name__ == "__main__":
    main()
