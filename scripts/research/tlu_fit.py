"""Spec 046 development: fit the uncertainty statement on one ``run14`` record (all splits
pooled, one fit: FR-004) and read it on another, by split, thirds of the bound (cut points from
the fit record) and agreeing or disputed candidates (declared history's probability ≥ 0.9 or
not).

    uv run python scripts/research/tlu_fit.py <fit record dir> <check record dir> <out dir>
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import numpy as np

from tma2.timelate.study14 import (
    coverage_ci,
    fit_scales,
    fit_temperature,
    history_rows,
    p_declared,
    period_inputs,
    read_rows,
    reliability,
)

DISPUTED = 0.9


def load(d: Path) -> dict[str, tuple[dict[str, np.ndarray], list[dict[str, Any]]]]:
    s = json.loads((d / "summary.json").read_text())
    out = {}
    for split in s["splits"]:
        z = np.load(d / f"{split}.errors.npz")
        out[split] = (
            {k: z[k] for k in z.files},
            json.loads((d / f"{split}.periods.json").read_text()),
        )
    return out


def pooled(
    rec: dict[str, Any], temp: float
) -> tuple[dict[str, np.ndarray], np.ndarray, np.ndarray]:
    xs, splits, pdis = [], [], []
    for split, (arr, recs) in rec.items():
        x = period_inputs(arr, recs, temp)
        x["bound"] = arr["bound"].astype(np.float64)
        hs = {h["ordinal"]: h for h in history_rows(recs)}
        pd = np.array(
            [p_declared(hs[int(o)], temp) if int(o) in hs else np.nan for o in x["period"]]
        )
        # periods are unique within a split only: offset ordinals by split
        x["period"] = x["period"] + 10_000_000 * len(xs)
        xs.append(x)
        splits += [split] * x["err"].shape[0]
        pdis.append(pd)
    cat = {k: np.concatenate([x[k] for x in xs]) for k in xs[0]}
    return cat, np.array(splits), np.concatenate(pdis)


def main() -> None:
    fit_dir, chk_dir, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    out.mkdir(parents=True, exist_ok=True)
    fit_rec, chk_rec = load(fit_dir), load(chk_dir)
    hs_fit = [h for _a, r in fit_rec.values() for h in history_rows(r)]
    temp = fit_temperature(hs_fit)
    t = temp["temperature"]
    xf, _sf, _pf = pooled(fit_rec, t)
    scales = fit_scales(xf)
    cuts = np.nanquantile(
        xf["bound"][:, 0] if xf["bound"].ndim > 1 else xf["bound"], [1 / 3, 2 / 3]
    )
    xc, sc, pc = pooled(chk_rec, t)
    bound = xc["bound"][:, 0] if xc["bound"].ndim > 1 else xc["bound"]
    third = np.digitize(bound, cuts)
    slices: dict[str, np.ndarray] = {"all": np.ones(sc.size, dtype=bool)}
    for s in np.unique(sc):
        slices[f"split={s}"] = sc == s
    for k, name in enumerate(("tight", "middle", "loose")):
        slices[f"bound={name}"] = third == k
    slices["agreeing"] = pc >= DISPUTED
    slices["disputed"] = pc < DISPUTED
    readings = {}
    for name, m in slices.items():
        readings[name] = {
            "rows": read_rows(xc, scales, m),
            "coverage_ci": coverage_ci(xc, scales, m),
        }
    hist = {
        "fit": reliability(hs_fit, t),
        "check": reliability([h for _a, r in chk_rec.values() for h in history_rows(r)], t),
        "check_by_split": {s: reliability(history_rows(r), t) for s, (_a, r) in chk_rec.items()},
    }
    summary = {
        "fit_record": str(fit_dir),
        "check_record": str(chk_dir),
        "temperature": temp,
        "scales": scales,
        "bound_cuts": cuts.tolist(),
        "intervals": readings,
        "history": hist,
    }
    (out / "fit.json").write_text(json.dumps(summary, indent=1) + "\n")
    lines = [
        "| slice | quantity | rows | undetermined | coverage [95%] | median NSE | score ÷ constant |",
        "|---|---|---|---|---|---|---|",
    ]
    for name, r in readings.items():
        for q, v in r["rows"].items():
            lo, hi = r["coverage_ci"][q]
            lines.append(
                f"| {name} | {q} | {v['rows']} | {v['undetermined']:.2f} | {v['coverage']:.3f} "
                f"[{lo:.3f}, {hi:.3f}] | {v['median_nse']:.2f} | {v['score'] / v['score_constant']:.2f} |"
            )
    print("temperature", temp)
    print("scales", json.dumps(scales))
    (out / "tables.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    print("history check", json.dumps(hist["check"], indent=1))


if __name__ == "__main__":
    main()
