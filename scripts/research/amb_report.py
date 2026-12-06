"""Spec 047 development: the ambiguity report read offline from spec 046's stored runs.

    uv run python scripts/research/amb_report.py --fit <run dir> --check <run dir> [--also <dir>...] --out <dir>

Per period (``ctl``'s declared history and its pooled candidates, ``run14`` records): the
alternatives (candidates that are not the declared history at 120 s, edge-aware), each with its
evidence gap and the largest log range ratio and course difference between its track and the
declared one over the scored rows. The flag (margin m, range line r, course line c) fires where an
alternative within m has a range ratio over r or a course difference over c at some row. Its lines
are chosen on the fit run (the most informative flag among those flagging 15 to 50% of periods);
the check runs are read at those lines. Controls at the same share flagged: the evidence gap alone,
and spec 046's frozen history probability. Nothing reads the truth except the scores.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import numpy as np

from tma2.timelate.match import same_history
from tma2.timelate.study14 import (
    TOL,
    Z90,
    cand_weights,
    history_rows,
    p_declared,
    spread,
    stated,
    stated_p,
    wrap,
)

ROOT = Path(__file__).resolve().parents[2]
FROZEN = json.loads((ROOT / "configs/timelate/tl-u-statement.json").read_text())
MARGINS = (1.0, 2.0, 3.0, 5.0, 8.0)
RANGE_LINES = (1.05, 1.1, 1.2, 1.35, 1.5, 2.0)
COURSE_LINES = (10.0, 20.0, 30.0, 45.0, 90.0, 999.0)
SPLITS = ("man2", "shift", "quiet", "man2-corr", "man2-out", "man2-bias")


def _spans(x: dict[str, Any]) -> np.ndarray:
    return np.asarray(x["spans"], dtype=np.float64).reshape(-1, 2)


def periods(run: Path, split: str) -> list[dict[str, Any]]:
    """One row per answered period: the declared track's and alternatives' quantities, the
    truth's, the evidences and whether the declared history is right."""
    recs = json.loads((run / f"{split}.periods.json").read_text())
    arr = np.load(run / f"{split}.errors.npz")
    hs = {h["ordinal"]: h for h in history_rows(recs)}
    out = []
    for r in recs:
        c = r["ctl"]
        if c.get("failed") or r["ordinal"] not in hs:
            continue
        rows = np.flatnonzero(arr["period"] == r["ordinal"])
        if rows.size == 0:
            continue
        q = arr["q_ctl"][rows].astype(np.float64)  # [n, 11, 3]
        dec = _spans(c)
        top = max(hs[r["ordinal"]]["same"])
        alts = []
        for j, x in enumerate(c["cands"][: q.shape[1] - 1]):
            if same_history(dec, _spans(x), TOL):
                continue
            qa = q[:, 1 + j]
            if not np.isfinite(qa[:, 0]).any():
                continue
            dr = np.nanmax(np.abs(qa[:, 0] - q[:, 0, 0]))
            dc = np.degrees(np.nanmax(np.abs(wrap(qa[:, 1] - q[:, 0, 1]))))
            alts.append({"gap": top - x["evidence"], "dr": float(dr), "dc": float(dc), "j": j})
        truth = arr["q_true"][rows].astype(np.float64)
        sd = arr["sd_ctl"][rows].astype(np.float64)
        ev = np.full(q.shape[1] - 1, np.nan)
        k = min(len(c["cands"]), ev.size)
        ev[:k] = [x["evidence"] for x in c["cands"][:k]]
        sb = spread(q, cand_weights(ev, FROZEN["temperature"]))
        e0 = np.abs(q[:, 0, 0] - truth[:, 0])
        out.append(
            {
                "ordinal": r["ordinal"],
                "right": hs[r["ordinal"]]["right"],
                "manoeuvres": len(r["true"]),
                "err": float(np.nanmedian(e0)),
                "alts": alts,
                "q": q,
                "sd": sd,
                "sb": sb,
                "truth": truth,
                "p046": stated_p(hs[r["ordinal"]], FROZEN),
                "p_t": p_declared(hs[r["ordinal"]], FROZEN["temperature"]),
            }
        )
    return out


def flag(p: dict[str, Any], m: float, r: float, c: float) -> bool:
    return any(a["gap"] <= m and (a["dr"] >= np.log(r) or a["dc"] >= c) for a in p["alts"])


def envelope(p: dict[str, Any], m: float) -> float:
    """Share of rows where the truth's log range lies within the declared track and its
    alternatives inside the margin (the declared track alone when there are none)."""
    keep = [0] + [1 + a["j"] for a in p["alts"] if a["gap"] <= m]
    lr = p["q"][:, keep, 0]
    lo, hi = np.nanmin(lr, axis=1), np.nanmax(lr, axis=1)
    t = p["truth"][:, 0]
    ok = np.isfinite(t) & np.isfinite(lo)
    return (
        float(np.mean((t[ok] >= lo[ok] - 1e-9) & (t[ok] <= hi[ok] + 1e-9))) if ok.any() else np.nan
    )


def intervals(p: dict[str, Any], m: float) -> tuple[float, float, float, float]:
    """Range rows covered, and mean half-width: spec 046's stated 90% interval about the
    declared track, against the union of the declared track's and each alternative's within
    interval (a x Laplace sd) over the alternatives inside the margin."""
    sc = FROZEN["scales"]["range"]
    t = p["truth"][:, 0]
    half = Z90 * stated(p["sd"][:, 0, 0], p["sb"][:, 0], sc["a"], sc["b"])
    c46 = np.abs(p["q"][:, 0, 0] - t) <= half
    keep = [0] + [1 + a["j"] for a in p["alts"] if a["gap"] <= m]
    lo = np.nanmin(p["q"][:, keep, 0] - Z90 * sc["a"] * p["sd"][:, keep, 0], axis=1)
    hi = np.nanmax(p["q"][:, keep, 0] + Z90 * sc["a"] * p["sd"][:, keep, 0], axis=1)
    cu = (t >= lo) & (t <= hi)
    ok = np.isfinite(t) & np.isfinite(half) & np.isfinite(lo) & np.isfinite(hi)
    if not ok.any():
        return (np.nan,) * 4
    return (
        float(c46[ok].mean()),
        float(np.mean(half[ok])),
        float(cu[ok].mean()),
        float(np.mean((hi - lo)[ok] / 2)),
    )


def _boot_diff(a: np.ndarray, b: np.ndarray, reps: int = 2000, seed: int = 47) -> list[float]:
    rng = np.random.default_rng(seed)
    d = []
    for _ in range(reps):
        x = a[rng.integers(0, a.size, a.size)] if a.size else a
        y = b[rng.integers(0, b.size, b.size)] if b.size else b
        d.append(np.mean(x) - np.mean(y) if x.size and y.size else np.nan)
    lo, hi = np.nanpercentile(d, [2.5, 97.5])
    return [float(lo), float(hi)]


def reading(ps: list[dict[str, Any]], f: np.ndarray) -> dict[str, Any]:
    """Declared right and median error, flagged and not; the difference with its interval."""
    right = np.array([p["right"] for p in ps], dtype=np.float64)
    err = np.array([p["err"] for p in ps])
    out: dict[str, Any] = {"n": len(ps), "flagged": int(f.sum()), "share": float(f.mean())}
    for k, sel in (("flagged", f), ("unflagged", ~f)):
        out[k + "_right"] = float(right[sel].mean()) if sel.any() else None
        out[k + "_err"] = float(np.median(err[sel])) if sel.any() else None
    out["right_diff"] = (
        float(right[f].mean() - right[~f].mean()) if f.any() and (~f).any() else None
    )
    out["right_diff_ci"] = _boot_diff(right[f], right[~f])
    wrong = right == 0
    out["wrong_caught"] = float(f[wrong].mean()) if wrong.any() else None
    return out


def matched(score: np.ndarray, share: float) -> np.ndarray:
    """Flag the share of periods with the largest score (ties broken by order)."""
    k = int(round(share * score.size))
    f = np.zeros(score.size, dtype=bool)
    if k:
        f[np.argsort(-score, kind="stable")[:k]] = True
    return f


def evaluate(ps: list[dict[str, Any]], m: float, r: float, c: float) -> dict[str, Any]:
    f = np.array([flag(p, m, r, c) for p in ps])
    out = {"lines": {"margin": m, "range": r, "course": c}, "flag": reading(ps, f)}
    share = float(f.mean()) if ps else 0.0
    gap = np.array([-min([a["gap"] for a in p["alts"]], default=np.inf) for p in ps])
    out["control_gap"] = reading(ps, matched(gap, share))
    out["control_p046"] = reading(ps, matched(-np.array([p["p046"] for p in ps]), share))
    env = np.array([envelope(p, m) for p in ps])
    env0 = np.array([envelope(p, -np.inf) for p in ps])
    out["envelope"] = {
        "flagged": float(np.nanmean(env[f])) if f.any() else None,
        "flagged_declared_only": float(np.nanmean(env0[f])) if f.any() else None,
        "unflagged": float(np.nanmean(env[~f])) if (~f).any() else None,
    }
    iv = np.array([intervals(p, m) for p in ps]).reshape(-1, 4)
    names = ("cover_046", "half_046", "cover_union", "half_union")
    out["intervals"] = {
        k: {n: (float(np.nanmean(iv[sel, i])) if sel.any() else None) for i, n in enumerate(names)}
        for k, sel in (("flagged", f), ("unflagged", ~f))
    }
    man = np.array([p["manoeuvres"] for p in ps])
    out["by_manoeuvres"] = {
        str(k): {"n": int(s.sum()), "share_flagged": float(f[s].mean())}
        for k, s in (("0", man == 0), ("1", man == 1), ("2", man == 2), ("3+", man >= 3))
        if s.any()
    }
    return out


def choose(ps: list[dict[str, Any]]) -> tuple[float, float, float]:
    """The lines whose flag separates "declared right" most (largest right rate unflagged minus
    flagged) among those flagging 15 to 50% of periods."""
    best = (-np.inf, (3.0, 1.2, 30.0))
    right = np.array([p["right"] for p in ps], dtype=np.float64)
    for m in MARGINS:
        for r in RANGE_LINES:
            for c in COURSE_LINES:
                f = np.array([flag(p, m, r, c) for p in ps])
                if not 0.15 <= f.mean() <= 0.5:
                    continue
                d = right[~f].mean() - right[f].mean()
                if d > best[0]:
                    best = (d, (m, r, c))
    return best[1]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--fit", required=True)
    ap.add_argument("--check", required=True)
    ap.add_argument("--also", nargs="*", default=[])
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    fit = periods(Path(a.fit), "man2")
    lines = choose(fit)
    res: dict[str, Any] = {"lines": dict(zip(("margin", "range", "course"), lines, strict=True))}
    res["fit"] = evaluate(fit, *lines)
    for name, run in (("check", a.check), *((Path(x).name, x) for x in a.also)):
        res[name] = {
            sp: evaluate(periods(Path(run), sp), *lines)
            for sp in SPLITS
            if (Path(run) / f"{sp}.periods.json").exists()
        }
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res["lines"]))
    for name in ("check", *(Path(x).name for x in a.also)):
        for sp, v in res[name].items():
            fl, g, p = v["flag"], v["control_gap"], v["control_p046"]
            print(
                f"{name[:14]:14s} {sp:10s} n={fl['n']:3d} share={fl['share']:.2f} "
                f"right flag/unflag {fl['flagged_right']} / {fl['unflagged_right']} "
                f"diff {fl['right_diff']} {fl['right_diff_ci']} | gap {g['right_diff']} | "
                f"p046 {p['right_diff']} | iv {v['intervals']['flagged']}"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
