"""Spec 052, T007: read the development run (runner run11, plan ``tl-w-dev.json``).

For each kind of target (real, Annex B twin, wander twin) and each wander intensity k:
``ctl`` ÷ ``ctl-w-k`` per period (range first, course and speed beside, range by thirds of the
bound), by derived-manoeuvre count (quiet, one or two, more), the declarations on quiet periods
and the run time. Then the plan's rule (section 5): the k with the largest median per-period
ratio on real tracks among those with no median loss on Annex B twins. Development only.

    PYTHONPATH=src python scripts/research/wander_dev_read.py <run dir> --out <json>
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import numpy as np

from tma2.real.split import MAX_DERIVED
from tma2.real.study import _Z, days_of, full_reading, manoeuvre_counts, period_medians, ratio

CTL = "ctl-d1-q0.01"
KINDS = ("real", "twin", "wander")


def load(run: Path, kind: str, suffix: str = "val") -> tuple[dict[str, Any], list[dict[str, Any]]]:
    z = dict(np.load(run / f"{kind}-{suffix}.errors.npz"))
    recs = json.loads((run / f"{kind}-{suffix}.periods.json").read_text())
    return z, recs


def keep(z: dict[str, Any], recs: list[dict[str, Any]], ords: set[int]) -> None:
    k = np.isin(z["period"], sorted(ords))
    for key in list(z):
        if z[key].shape[:1] == k.shape:
            z[key] = z[key][k]
    recs[:] = [r for r in recs if r["ordinal"] in ords]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("run", type=Path)
    ap.add_argument("--plan", type=Path, default=Path("configs/timelate/tl-w-dev.json"))
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--suffix", default="val")
    a = ap.parse_args()
    plan = json.loads(a.plan.read_text())
    ks = [f"ctl-w-k{float(k):g}" for k in plan["settings"]["wander_k"]]
    step2 = bool(plan["settings"].get("wander_mean"))
    if step2:  # each also with the wander's posterior mean (step 2)
        ks += [f"{n}-m" for n in ks]
    kinds = [k for k in KINDS if f"{k}-{a.suffix}" in plan["splits"]]
    data = {k: load(a.run, k, a.suffix) for k in kinds}
    # real periods over MAX_DERIVED are left out everywhere (spec 049, addendum 1)
    real_true = {r["ordinal"]: len(r["true"]) for r in data["real"][1]}
    ords = set.intersection(*[{r["ordinal"] for r in data[k][1]} for k in kinds])
    ords = {o for o in ords if real_true.get(o, 99) <= MAX_DERIVED}
    for k in kinds:
        keep(*data[k], ords)
    blk = plan["splits"][f"real-{a.suffix}"]["real"]
    out: dict[str, Any] = {"periods": len(ords), "systems": ks}
    for kind in kinds:
        z, recs = data[kind]
        ids, M, bound = period_medians(_Z(z))
        days = days_of(blk["split"], int(ids.max()) + 1, int(blk.get("stride", 1)))[ids]
        nder = np.array([real_true[int(i)] for i in ids])  # the real track's derived count
        cls = np.where(nder == 0, "quiet", np.where(nder <= 2, "one-two", "more"))
        res: dict[str, Any] = {"median_error": {s: float(np.nanmedian(M[s][:, 0])) for s in M}}
        for s in ks:
            if s not in M:
                continue
            r = full_reading(M[CTL], M[s], days, bound)
            r["by_real_derived"] = {
                c: ratio(M[CTL][cls == c, 0], M[s][cls == c, 0], days[cls == c])
                for c in ("quiet", "one-two", "more")
            }
            res[f"ctl / {s}"] = r
        res["declarations"] = {s: manoeuvre_counts(recs, s) for s in (CTL, *ks) if s in M}
        quiet_real = [r for r in recs if real_true[r["ordinal"]] == 0]
        res["declared_on_real_quiet"] = {
            s: float(np.mean([len(r["histories"].get(s, {}).get("spans", [])) for r in quiet_real]))
            for s in (CTL, *ks)
        }
        sec: dict[str, list[float]] = {s: [] for s in ("ctl", *ks)}
        for r in recs:  # ctl's own time: every timed part of run4's control except the reference
            sd = r["seconds"]
            sec["ctl"].append(sum(v for k, v in sd.items() if "/" in k))
            for s in ks:
                if s in sd:
                    sec[s].append(sd[s])
        res["seconds_median"] = {s: float(np.median(v)) for s, v in sec.items() if v}
        res["seconds_p90"] = {s: float(np.quantile(v, 0.9)) for s, v in sec.items() if v}
        out[kind] = res

    def med(kind: str, s: str) -> float:
        return float(out[kind][f"ctl / {s}"]["range"]["median_ratio"])

    if "wander" not in kinds:  # experiments/20261205-wander-ctlw-confirm/protocol.md
        r = out["real"]["ctl / ctl-w-k0.25-m"]["range"]["interval"]
        ok, best, stop = [], "ctl-w-k0.25-m", not r[0] > 1.0
    elif step2:  # experiments/20261205-wander-ctlw-dev2/protocol.md
        ok = [s for s in ks if s.endswith("-m") and med("twin", s) >= 0.95]
        best = max(ok, key=lambda s: med("real", s), default=None)
        stop = best is None or med("real", best) <= 1.0 or med("wander", best) <= 1.0
    else:  # the plan's rule (section 5)
        ok = [s for s in ks if med("twin", s) >= 1.0]
        best = max(ok, key=lambda s: med("real", s), default=None)
        stop = best is None or med("real", best) <= 1.0
    out["rule"] = {"eligible": ok, "chosen": best, "stop": stop}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out["rule"], indent=1))
    for kind in kinds:
        for s in ks:
            r = out[kind].get(f"ctl / {s}")
            if r:
                g = r["range"]
                print(
                    f"{kind:7s} {s}: gm {g['geometric_mean']:.3f} {g['interval']} "
                    f"median {g['median_ratio']:.3f}"
                )


if __name__ == "__main__":
    main()
