"""Spec 041 supplement, written after the review panel (post hoc; nothing here is registered).

    uv run python scripts/research/hc_supplement.py <held runs> <man runs> <scan dir> <out>

1. What a false manoeuvre costs: on held-course engagements, each system's error against the
   truth (per-engagement median over the scored rows), cut-hard ÷ cut-ctl paired, and cut-ctl
   split by whether it declared a manoeuvre.
2. Who pays on manoeuvring engagements: the share of engagements unchanged by the hardening,
   the ratio among those that change, the ratio trimmed 5% at both ends.
3. Systems the record left out: cut-hard ÷ the fine-tuned regressors; C with edited bearings ÷
   cut-hard.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from sl_e1 import _declared  # noqa: E402

BOOT = 2000
Q = ("range", "course", "speed")


def per_eng(e: Any, name: str) -> dict[int, np.ndarray]:
    a, o = np.abs(e[f"err_{name}"]), e["ordinal"]
    return {
        int(j): np.median(a[o == j], axis=0) for j in np.unique(o) if np.isfinite(a[o == j]).all()
    }


def gm(lr: np.ndarray, rng: np.random.Generator) -> dict[str, Any]:
    b = lr[rng.integers(0, lr.size, (BOOT, lr.size))].mean(1)
    return {"n": int(lr.size), "ratio": float(np.exp(lr.mean())),
            "ci": [float(np.exp(np.quantile(b, 0.025))), float(np.exp(np.quantile(b, 0.975)))]}  # fmt: skip


def pair(
    a: dict[int, np.ndarray], b: dict[int, np.ndarray], c: int, keep: set[int] | None = None
) -> np.ndarray:
    ks = [k for k in a if k in b and (keep is None or k in keep) and a[k][c] > 0 and b[k][c] > 0]
    return np.array([math.log(a[k][c] / b[k][c]) for k in ks])


def main() -> int:
    held, man, scan, out = (Path(x) for x in sys.argv[1:5])
    rng = np.random.default_rng(41)
    changed = {e["ordinal"] for p in scan.glob("scannull-off-*.json")
               for e in json.loads(p.read_text())["engagements"] if e["target_changes"]}  # fmt: skip
    res: dict[str, Any] = {"held": {}, "man": {}}
    lines = ["# Supplement (post hoc, after the panel; not registered)", "",
             "## What a false manoeuvre costs: error on held-course targets", "",
             "| condition | quantity | cut-ctl median | cut-hard median | cut-hard ÷ cut-ctl | "
             "cut-ctl where it declared ÷ where it did not | one leg ÷ cut-hard |",
             "|---|---|---|---|---|---|---|"]  # fmt: skip
    for cdir in sorted(p for p in held.iterdir() if (p / "errors.npz").exists()):
        e = np.load(cdir / "errors.npz")
        ctl, hard = per_eng(e, "cut-ctl"), per_eng(e, "cut-hard")
        one = per_eng(e, "one_leg") if "err_one_leg" in e else {}
        ok = {k for k in ctl if k not in changed}
        dec = _declared(cdir / "predictions", "cut-ctl")
        flag: dict[int, bool] = {}
        for (o, _k), spans in dec.items():
            flag[o] = flag.get(o, False) or len(spans) > 0
        res["held"][cdir.name] = {}
        for c, q in enumerate(Q):
            r = gm(pair(hard, ctl, c, ok), rng)
            yes = np.array([ctl[k][c] for k in ok if flag.get(k)])
            no = np.array([ctl[k][c] for k in ok if not flag.get(k)])
            split = float(np.median(yes) / np.median(no)) if yes.size and no.size else float("nan")
            ol = gm(pair(one, hard, c, ok), rng) if one else {"ratio": float("nan"), "ci": [0, 0]}
            mc = float(np.median([ctl[k][c] for k in ok]))
            mh = float(np.median([hard[k][c] for k in ok if k in hard]))
            res["held"][cdir.name][q] = {"hard_over_ctl": r, "ctl_declared_over_not": split,
                                         "n_declared": int(yes.size), "ctl_median": mc,
                                         "hard_median": mh, "one_leg_over_hard": ol}  # fmt: skip
            lines.append(f"| {cdir.name} | {q} | {mc:.4g} | {mh:.4g} | {r['ratio']:.3f} "
                         f"[{r['ci'][0]:.3f}, {r['ci'][1]:.3f}] | {split:.2f} (n {yes.size}) | "
                         f"{ol['ratio']:.3f} |")  # fmt: skip
    lines += ["", "## False manoeuvres by length of history (share of scored moments with one)", "",
              "| condition | system | under 40 min | 40 to 60 | 60 to 90 | over 90 | all moments | "
              "moments with two or more |", "|---|---|---|---|---|---|---|---|"]  # fmt: skip
    bands = ((0, 240), (240, 360), (360, 540), (540, 10**9))
    for cdir in sorted(p for p in held.iterdir() if (p / "predictions").exists()):
        res["held"].setdefault(cdir.name, {})["by_prefix"] = {}
        for name in ("cut-ctl", "cut-hard"):
            dec = {
                k: v
                for k, v in _declared(cdir / "predictions", name).items()
                if k[0] not in changed
            }
            cells = []
            for lo, hi in bands:
                x = [len(v) > 0 for (_o, k), v in dec.items() if lo <= k < hi]
                cells.append((float(np.mean(x)) if x else float("nan"), len(x)))
            allm = float(np.mean([len(v) > 0 for v in dec.values()]))
            two = float(np.mean([len(v) > 1 for v in dec.values()]))
            res["held"][cdir.name]["by_prefix"][name] = {
                "bands": cells,
                "all": allm,
                "two_or_more": two,
            }
            lines.append(f"| {cdir.name} | {name} | " + " | ".join(f"{a:.3f} (n {n})" for a, n in cells)
                         + f" | {allm:.3f} | {two:.3f} |")  # fmt: skip
    lines += ["", "## Who pays on manoeuvring targets (range)", "",
              "| condition | unchanged | ratio among changed | trimmed 5% both ends | "
              "cut-hard ÷ regressor (range, course, speed) | C edited ÷ cut-hard |",
              "|---|---|---|---|---|---|"]  # fmt: skip
    for cdir in sorted(p for p in man.iterdir() if (p / "errors.npz").exists()):
        e = np.load(cdir / "errors.npz")
        ctl, hard, ced = per_eng(e, "cut-ctl"), per_eng(e, "cut-hard"), per_eng(e, "c2-edit")
        lr = pair(hard, ctl, 0)
        same = np.abs(lr) < 1e-9
        s = np.sort(lr)
        t = s[int(0.05 * s.size) : s.size - int(0.05 * s.size)]
        ft = [per_eng(e, f"ft-s{i}") for i in (1, 2, 3) if f"err_ft-s{i}" in e]
        reg = (
            [float(np.exp(np.mean([pair(hard, f, c).mean() for f in ft]))) for c in range(3)]
            if ft
            else []
        )
        ce = gm(pair(ced, hard, 0), rng)
        res["man"][cdir.name] = {"unchanged": float(same.mean()),
                                 "ratio_changed": float(np.exp(lr[~same].mean())),
                                 "trimmed": float(np.exp(t.mean())), "hard_over_regressor": reg,
                                 "c2_edit_over_hard": ce}  # fmt: skip
        lines.append(f"| {cdir.name} | {same.mean():.2f} | {np.exp(lr[~same].mean()):.3f} | "
                     f"{np.exp(t.mean()):.3f} | " + ", ".join(f"{x:.2f}" for x in reg)
                     + f" | {ce['ratio']:.3f} [{ce['ci'][0]:.3f}, {ce['ci'][1]:.3f}] |")  # fmt: skip
    out.mkdir(parents=True, exist_ok=True)
    (out / "supplement.json").write_text(json.dumps(res, indent=1) + "\n")
    (out / "supplement.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
