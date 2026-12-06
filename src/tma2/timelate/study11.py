"""Readings of spec 042 from ``run16`` shards (developed as ``run11``): what each of prior
version 4's repairs, alone and together, changes in ``ctl``, on the same periods.

For each system against ``ctl`` (the variant with no repairs):

* the declared track's error in range, course and speed, paired period by period (``paired``:
  geometric mean with a period bootstrap, median ratio, shares better, twice as good and twice
  as bad, period count), a both-end trim, and by thirds of the period's median bound;
* the held-course false-manoeuvre rate (periods with no true manoeuvre that declare one);
* the share of one-manoeuvre targets called quiet;
* the share of periods whose first candidate is the true history (match tolerance 120 s, one
  rule for manoeuvres cut by the period's edge), and the same for the declared history.

Conditions read cost (paired ratios), never counts alone.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from .match import same_history
from .study import paired, wilson
from .study3 import whole_true
from .study6 import QUANTITIES, kinds_of_period, medians3

CONTROL = "ctl"
MATCH_S = 120.0
TRIM = 0.1  # both-end trim of the per-period log ratios
MIN_PERIODS = 5


def trimmed(a: np.ndarray, b: np.ndarray, share: float = TRIM) -> dict[str, float]:
    """The geometric mean of a ÷ b with ``share`` of the per-period log ratios cut at each
    end."""
    d = np.sort(np.log(a) - np.log(b))
    k = int(math.floor(share * d.size))
    kept = d[k : d.size - k] if d.size - 2 * k > 0 else d
    return {"geometric_mean": float(np.exp(kept.mean())), "periods": int(kept.size)}


def _pairs(
    med: dict[str, np.ndarray], a: str, b: str, keep: np.ndarray | None = None
) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for q, name in enumerate(QUANTITIES):
        ok = np.isfinite(med[a][:, q]) & np.isfinite(med[b][:, q])
        ok &= (med[a][:, q] > 0) & (med[b][:, q] > 0)
        if keep is not None:
            ok &= keep
        if int(ok.sum()) >= MIN_PERIODS:
            out[name] = {
                **paired(med[a][ok, q], med[b][ok, q]),
                "trimmed": trimmed(med[a][ok, q], med[b][ok, q]),
            }
    return out


def _false_on_quiet(periods: list[dict[str, Any]], system: str) -> dict[str, Any]:
    rows = [r for r in periods if not r["true"] and system in r["systems"]]
    k = sum(1 for r in rows if r["systems"][system].get("spans"))
    return wilson(k, len(rows))


def _one_called_quiet(periods: list[dict[str, Any]], system: str) -> dict[str, Any]:
    rows = [
        r for r in periods if len(r["true"]) == 1 and whole_true(r) == 1 and system in r["systems"]
    ]
    k = sum(1 for r in rows if not r["systems"][system].get("spans"))
    return wilson(k, len(rows))


def _right(periods: list[dict[str, Any]], system: str, which: str) -> dict[str, Any]:
    rows = [r for r in periods if system in r["systems"] and not r["systems"][system].get("failed")]
    k = 0
    for r in rows:
        h = r["systems"][system]
        found = h["first"]["spans"] if which == "first" else h["spans"]
        k += int(same_history(r["true"], found, MATCH_S, r["true_cut"]))
    return wilson(k, len(rows))


def study_split11(arr: dict[str, np.ndarray], periods: list[dict[str, Any]]) -> dict[str, Any]:
    ids, med, pb = medians3(arr)
    kinds = kinds_of_period(ids, pb, {})
    systems = [k for k in med if k != "c2"]
    out: dict[str, Any] = {"periods": len(periods), "systems": {}}
    for s in systems:
        row: dict[str, Any] = {
            "false_on_quiet": _false_on_quiet(periods, s),
            "one_called_quiet": _one_called_quiet(periods, s),
            "first_right": _right(periods, s, "first"),
            "declared_right": _right(periods, s, "declared"),
            "seconds_median": float(
                np.median([r["systems"][s]["seconds"] for r in periods if s in r["systems"]])
            ),
        }
        if s != CONTROL and CONTROL in med:
            row["ctl_over_system"] = _pairs(med, CONTROL, s)
            row["by_bound"] = {
                k: _pairs(med, CONTROL, s, m) for k, m in kinds.items() if k.startswith("bound_")
            }
        out["systems"][s] = row
    return out


def rule_output(reading: dict[str, Any], rule: dict[str, Any]) -> dict[str, Any]:
    """The registered rule (spec 042's plan): for ``rule["system"]`` against ``ctl``,

    * harm: on any split of ``rule["harm_splits"]``, ``ctl`` ÷ system has its upper limit
      below 1 in any of ``rule["quantities"]`` (the system shown worse);
    * non-inferior: on every split of ``rule["noninferior_splits"]``, ``ctl`` ÷ system in
      range has its lower limit at or above ``rule["margin"]``.

    Outcome "keep ctl" on harm; "replace" when there is no harm and every non-inferiority
    clause holds; else "not separated"."""
    system = str(rule["system"])
    harm: list[str] = []
    missing: list[str] = []
    for split in rule["harm_splits"]:
        row = ((reading.get(split) or {}).get("systems") or {}).get(system)
        if row is None:
            missing.append(split)
            continue
        for q in rule["quantities"]:
            d = (row.get("ctl_over_system") or {}).get(q)
            if d is None:
                missing.append(f"{split}/{q}")
            elif d["hi"] < 1.0:
                harm.append(f"{split}/{q}")
    noninf: dict[str, bool] = {}
    for split in rule["noninferior_splits"]:
        row = ((reading.get(split) or {}).get("systems") or {}).get(system) or {}
        d = (row.get("ctl_over_system") or {}).get("range")
        noninf[split] = bool(d is not None and d["lo"] >= float(rule["margin"]))
    if missing:
        outcome = "incomplete"
    elif harm:
        outcome = "keep ctl"
    elif all(noninf.values()):
        outcome = "replace"
    else:
        outcome = "not separated"
    return {"outcome": outcome, "harm": harm, "noninferior": noninf, "missing": missing}
