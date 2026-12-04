"""Readings of spec 045 from ``run12`` shards: what each bearing-error model inside ``ctl``'s
search changes, at ``ctl``'s declaration and at each system's own tuned declaration.

The record holds every system's whole elimination path and every member's row errors, so the
declaration is read offline (``declare``, ``hedge.declared`` on stored evidences). The
tuning rule (plan, FR-006): per system, among the grid settings whose held-course
false-manoeuvre rate is not above ``ctl``'s at margin 1, quiet probability 0.01, the one with the
lowest median, over manoeuvring periods of the manoeuvring splits pooled, of the period's median
relative range error; ties to the setting nearest the standing one by grid steps; none
qualifying, the standing setting.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from .study import wilson
from .study6 import kinds_of_period, medians3
from .study11 import CONTROL, _false_on_quiet, _one_called_quiet, _pairs, _right

MARGINS = (0.5, 1.0, 2.0, 3.0, 5.0)
QUIETS = (0.001, 0.01, 0.05)
STANDING = (1.0, 0.01)
HELD = "quiet"


def _with_quiet(p: dict[str, Any], q: float) -> float:
    ev = float(p["evidence"])
    if q <= 0.0:
        return ev
    if len(p["spans"]):
        return ev + math.log(1.0 - q)
    legs = float(p["parts"]["legs"])
    return ev - legs + math.log(q + (1.0 - q) * math.exp(legs))


def declare(path: list[dict[str, Any]], margin: float, q: float) -> int:
    """``hedge.declared`` on a stored path."""
    i = 0
    while i + 1 < len(path) and _with_quiet(path[i], q) - _with_quiet(path[i + 1], q) < margin:
        i += 1
    return i


def label(system: str, setting: tuple[float, float]) -> str:
    return f"{system}@{setting[0]:g}/{setting[1]:g}"


def view(
    arr: dict[str, np.ndarray],
    periods: list[dict[str, Any]],
    system: str,
    setting: tuple[float, float],
) -> tuple[np.ndarray, dict[int, dict[str, Any]]]:
    """(the declared track's row errors [n, 4] under ``setting``, per ordinal the declared
    record: spans, kinds, first candidate, seconds, failed)."""
    perr = arr[f"perr_{system}"]
    err = np.full((perr.shape[0], 4), np.nan, dtype=np.float32)
    recs: dict[int, dict[str, Any]] = {}
    for r in periods:
        h = r["systems"].get(system)
        if h is None:
            continue
        if h.get("failed"):
            recs[int(r["ordinal"])] = {"failed": True, "seconds": h["seconds"], "spans": []}
            continue
        j = declare(h["path"], *setting)
        p = h["path"][j]
        recs[int(r["ordinal"])] = {
            "spans": p["spans"],
            "kinds": p["kinds"],
            "first": h["first"],
            "seconds": h["seconds"],
            "declared": j,
        }
        rows = arr["period"] == int(r["ordinal"])
        err[rows, :3] = perr[rows, min(j, perr.shape[1] - 1), :]
    return err, recs


def _composite(
    arr: dict[str, np.ndarray],
    periods: list[dict[str, Any]],
    pairs: list[tuple[str, tuple[float, float]]],
) -> tuple[dict[str, np.ndarray], list[dict[str, Any]]]:
    """Arrays and records whose systems are ``label(system, setting)`` for each pair."""
    out = {k: v for k, v in arr.items() if not k.startswith(("err_", "perr_"))}
    if "err_c2" in arr:
        out["err_c2"] = arr["err_c2"]
    views = {label(s, st): view(arr, periods, s, st) for s, st in pairs}
    recs = []
    for r in periods:
        rr = {k: v for k, v in r.items() if k != "systems"}
        rr["systems"] = {
            name: v[1][int(r["ordinal"])] for name, v in views.items() if int(r["ordinal"]) in v[1]
        }
        recs.append(rr)
    for name, (err, _r) in views.items():
        out[f"err_{name}"] = err
    return out, recs


# --- tuning ---------------------------------------------------------------------------------


def _range_medians(
    arr: dict[str, np.ndarray], err: np.ndarray, manoeuvring: set[int]
) -> list[float]:
    ids, med, _pb = medians3({"bound": arr["bound"], "period": arr["period"], "err_x": err})
    return [
        float(m)
        for i, m in zip(ids, med["x"][:, 0], strict=True)
        if int(i) in manoeuvring and np.isfinite(m)
    ]


def tune(
    splits: dict[str, tuple[dict[str, np.ndarray], list[dict[str, Any]]]], systems: list[str]
) -> dict[str, Any]:
    """The tuning rule on these splits (``HELD`` is the held-course split; every other split
    is a manoeuvring one, read on its periods with a true manoeuvre)."""
    grid = [(m, q) for m in MARGINS for q in QUIETS]
    held = splits.get(HELD)
    table: dict[str, Any] = {}
    out: dict[str, Any] = {}
    f0: float | None = None
    for s in [CONTROL, *[x for x in systems if x != CONTROL]]:
        rows: list[dict[str, Any]] = []
        for st in grid:
            false = None
            if held is not None:
                _err, recs = view(held[0], held[1], s, st)
                quiet = [r for r in held[1] if not r["true"] and int(r["ordinal"]) in recs]
                k = sum(1 for r in quiet if recs[int(r["ordinal"])].get("spans"))
                false = wilson(k, len(quiet))
            meds: list[float] = []
            for name, (arr, periods) in splits.items():
                if name == HELD:
                    continue
                err, _r = view(arr, periods, s, st)
                man = {int(r["ordinal"]) for r in periods if r["true"]}
                meds += _range_medians(arr, err, man)
            rows.append(
                {
                    "margin": st[0],
                    "quiet": st[1],
                    "false_on_quiet": false,
                    "median_range": float(np.median(meds)) if meds else float("nan"),
                    "periods": len(meds),
                }
            )
        table[s] = rows
        if s == CONTROL:
            f0 = (
                next(
                    r["false_on_quiet"]["rate"]
                    for r in rows
                    if (r["margin"], r["quiet"]) == STANDING
                )
                if held is not None
                else None
            )
        ok = [
            r
            for r in rows
            if f0 is None or (r["false_on_quiet"] is not None and r["false_on_quiet"]["rate"] <= f0)
        ]
        ok = [r for r in ok if np.isfinite(r["median_range"])]

        def steps(r: dict[str, Any]) -> int:
            return abs(MARGINS.index(r["margin"]) - MARGINS.index(STANDING[0])) + abs(
                QUIETS.index(r["quiet"]) - QUIETS.index(STANDING[1])
            )

        if ok:
            best = min(ok, key=lambda r: (r["median_range"], steps(r)))
            out[s] = {"margin": best["margin"], "quiet": best["quiet"], "fallback": False}
        else:
            out[s] = {"margin": STANDING[0], "quiet": STANDING[1], "fallback": True}
    return {
        "rule": "lowest median range error, held-course false rate not above ctl's (1, 0.01)",
        "control_false": f0,
        "chosen": out,
        "table": table,
    }


# --- readings -------------------------------------------------------------------------------


def _diagnostics(periods: list[dict[str, Any]], system: str) -> dict[str, Any]:
    hs = [
        r["systems"][system]
        for r in periods
        if system in r["systems"] and not r["systems"][system].get("failed")
    ]
    if not hs:
        return {}
    lag = [h["lag_one"] for h in hs if h.get("lag_one") is not None and np.isfinite(h["lag_one"])]
    share = [h["model"]["share"] for h in hs]
    bias = [h["bias"][0] for h in hs if h.get("bias")]
    ins = [h["beyond"]["inside"] for h in hs]
    outs = [h["beyond"]["outside"] for h in hs]

    def rate(xs: list[dict[str, int]]) -> float:
        n = sum(x["bearings"] for x in xs)
        return float(sum(x["beyond"] for x in xs) / n) if n else float("nan")

    return {
        "lag_one_median": float(np.median(lag)) if lag else float("nan"),
        "share_median": float(np.median(share)),
        "share_above_threshold": float(np.mean([x >= 0.2 for x in share])),
        "edited_median": float(np.median([h["model"]["edited"] for h in hs])),
        "bias0_median_deg": float(np.degrees(np.median(bias))) if bias else None,
        "beyond_inside": rate(ins),
        "beyond_outside": rate(outs),
    }


def study_split12(
    arr: dict[str, np.ndarray],
    periods: list[dict[str, Any]],
    systems: list[str],
    tuned: dict[str, dict[str, Any]] | None,
) -> dict[str, Any]:
    """Every system against ``ctl`` at the standing declaration and, with ``tuned``, each at
    its own (``ctl`` at its own too)."""
    own = (
        {s: (float(tuned[s]["margin"]), float(tuned[s]["quiet"])) for s in systems} if tuned else {}
    )
    pairs = [(s, STANDING) for s in systems] + [(s, st) for s, st in own.items()]
    carr, crecs = _composite(arr, periods, list(dict.fromkeys(pairs)))
    ids, med, pb = medians3(carr)
    kinds = kinds_of_period(ids, pb, {})
    out: dict[str, Any] = {"periods": len(periods), "systems": {}}
    for s in systems:
        row: dict[str, Any] = {"diagnostics": _diagnostics(periods, s)}
        for which, st, cst in (
            ("standing", STANDING, STANDING),
            *((("own", own[s], own[CONTROL]),) if own else ()),
        ):
            name, cname = label(s, st), label(CONTROL, cst)
            r: dict[str, Any] = {
                "setting": list(st),
                "false_on_quiet": _false_on_quiet(crecs, name),
                "one_called_quiet": _one_called_quiet(crecs, name),
                "first_right": _right(crecs, name, "first"),
                "declared_right": _right(crecs, name, "declared"),
                "seconds_median": float(
                    np.median(
                        [x["systems"][name]["seconds"] for x in crecs if name in x["systems"]]
                    )
                ),
            }
            if s != CONTROL:
                r["ctl_over_system"] = _pairs(med, cname, name)
                r["by_bound"] = {
                    k: _pairs(med, cname, name, m)
                    for k, m in kinds.items()
                    if k.startswith("bound_")
                }
            row[which] = r
        out["systems"][s] = row
    return out


def choose(reading: dict[str, Any], systems: list[str]) -> dict[str, Any]:
    """The plan's choice of ``ctl-robust`` from the development reading (own declarations):
    eligible if ``ctl`` ÷ system ≥ 0.95 in range, course and speed on ``man2`` and ``quiet``
    and the held-course false rate is not above ``ctl``'s by more than 0.02; among eligible,
    the highest mean log ratio in range over the mismatch splits pooled (periods weighted);
    nothing chosen if none is eligible or the best is below 1.05."""
    mismatch = [k for k in reading if k not in ("man2", HELD)]
    rows: dict[str, dict[str, Any]] = {}
    for s in systems:
        if s == CONTROL:
            continue
        ok = True
        why: list[str] = []
        for split in ("man2", HELD):
            r = (reading.get(split) or {}).get("systems", {}).get(s, {}).get("own")
            if r is None:
                ok, why = False, [*why, f"{split} missing"]
                continue
            for q in ("range", "course", "speed"):
                d = (r.get("ctl_over_system") or {}).get(q)
                if d is None or d["geometric_mean"] < 0.95:
                    ok, why = False, [*why, f"{split}/{q}"]
        c = reading.get(HELD, {}).get("systems", {}).get(CONTROL, {}).get("own")
        r = reading.get(HELD, {}).get("systems", {}).get(s, {}).get("own")
        if c and r and r["false_on_quiet"]["rate"] > c["false_on_quiet"]["rate"] + 0.02:
            ok, why = False, [*why, "false rate"]
        num = den = 0.0
        for split in mismatch:
            d = (
                reading[split]["systems"].get(s, {}).get("own", {}).get("ctl_over_system") or {}
            ).get("range")
            if d:
                num += math.log(d["geometric_mean"]) * d["periods"]
                den += d["periods"]
        pooled = math.exp(num / den) if den else float("nan")
        rows[s] = {"eligible": ok, "why_not": why, "pooled_mismatch_range": pooled}
    elig = {
        s: r for s, r in rows.items() if r["eligible"] and np.isfinite(r["pooled_mismatch_range"])
    }
    best = max(elig, key=lambda s: elig[s]["pooled_mismatch_range"]) if elig else None
    chosen = best if best is not None and elig[best]["pooled_mismatch_range"] >= 1.05 else None
    return {"chosen": chosen, "candidates": rows}
