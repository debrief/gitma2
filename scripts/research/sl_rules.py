"""Spec 040: apply the decision record's rules to the three quoted records.

    uv run python scripts/research/sl_rules.py <e1 record> <e2 scannull dir> <e3 record> <out>

Written after the quoted runs (not bound by the decision record): it only reads the summaries
the bound scripts wrote, plus the scan records for the share over T*. A rule fires only when
its interval lies wholly beyond its line.
"""

from __future__ import annotations

import glob
import json
import sys
from pathlib import Path

import numpy as np

BOOT = 2000


def main() -> int:
    e1 = json.loads((Path(sys.argv[1]) / "summary.json").read_text())["conditions"]
    e3 = json.loads((Path(sys.argv[3]) / "summary.json").read_text())
    out: dict[str, object] = {}

    md = e1["off"]["systems"]["c2"]["120"]["misses_detectable"]
    u, lo, hi = 1 - md["share"], 1 - md["ci"][1], 1 - md["ci"][0]
    out["H1"] = {
        "U": u, "ci": [lo, hi], "misses": md["n"],
        "outcome": "no headroom in fewer misses" if lo > 2 / 3
        else "H1 rejected" if hi < 1 / 3 else "undecided",
    }  # fmt: skip

    tstar = e1["all-central"]["median_cost"]
    rng = np.random.default_rng(40)
    by: dict[str, list[float]] = {}
    for path in sorted(glob.glob(f"{sys.argv[2]}/scannull-all-central-*.json")):
        for e in json.loads(Path(path).read_text())["engagements"]:
            if e["target_changes"]:
                continue
            for key, v in e["max"].items():
                if key.endswith("/edit") and v is not None:
                    by.setdefault(key, []).append(float(v))
    windows = {}
    for key, vals in by.items():
        x = (np.asarray(vals) > tstar).astype(float)
        b = x[rng.integers(0, x.size, (BOOT, x.size))].mean(1)
        windows[key] = {"n": int(x.size), "share_over": float(x.mean()),
                        "ci": [float(np.quantile(b, 0.025)), float(np.quantile(b, 0.975))]}  # fmt: skip
    ok = [k for k, w in windows.items() if w["ci"][1] < 0.10]
    out["H2"] = {"t_star": tstar, "windows": windows,
                 "outcome": f"achievable at T* on: {', '.join(sorted(ok))}" if ok
                 else "not achievable by a goodness-of-fit test alone"}  # fmt: skip

    def rng_of(name: str) -> dict[str, float]:
        r = e3["off"][name]["all"]["range"]
        return {"ratio": r["ratio"], "lo": r["lo"], "hi": r["hi"]}

    a, b2 = rng_of("T-shift-60"), rng_of("T-shift+60")
    worst = a if a["ratio"] >= b2["ratio"] else b2
    out["H3"] = {"T-shift-60": a, "T-shift+60": b2,
                 "outcome": "timing to better than a minute is the main requirement"
                 if worst["lo"] > 1.3 else "it is not" if worst["hi"] < 1.3 else "undecided"}  # fmt: skip
    st, so = rng_of("T-bounds"), rng_of("T-bounds-soft")
    best = st if st["ratio"] <= so["ratio"] else so
    out["H4"] = {"T-bounds": st, "T-bounds-soft": so,
                 "read": "T-bounds" if best is st else "T-bounds-soft",
                 "outcome": "the limits go into every system" if best["hi"] < 0.85
                 else "the rule does not fire"}  # fmt: skip
    d = rng_of("T-det")
    out["H5"] = {"T-det": d,
                 "outcome": "T-det replaces told-truth as the reference" if d["hi"] < 1.1
                 else "it does not" if d["lo"] > 1.1 else "undecided"}  # fmt: skip
    dest = Path(sys.argv[4])
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "rules.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
