"""Read ``drift_dev.py``'s shards: each treatment of the bearing errors as a system.

Per split and treatment: the fit told the true turns, the search declared as the display's
splitter declares (network's fits in the pool, weight 0.2, fewest turns within a score of 1),
turns found and invented at 120 s, steady periods given a turn, and the true turns by how
detectable they are. Then paired ratios between treatments.

    python scripts/research/drift_read.py --shards <dir> --out experiments/<id>
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import numpy as np
import split_fresh as sf
import split_read as sr
from judge_fresh import paired_ratio

WEIGHT, MARGIN, DETECTABLE = 0.2, 1.0, 25.0
ORDER = ("plain", "wide", "white", "oracle")


def system(d: dict[str, Any], prob: np.ndarray) -> dict[str, Any]:
    return sf.best(d["cands"] + d["path"] + d["fits"], prob, WEIGHT, MARGIN)


def read(periods: list[dict[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {"periods": len(periods), "by": {}, "pairs": {}}
    err: dict[str, dict[str, np.ndarray]] = {}
    for name in ORDER:
        if name not in periods[0]["by"]:
            continue
        found = inv = true = given = 0
        det_found, det_n, und_found, und_n = 0, 0, 0, 0
        told, got, widened = [], [], 0
        for r in periods:
            d = r["by"][name]
            s = system(d, np.array(r["prob"]))
            pairs = sr.pairs(s["spans"], r["true"], 120.0)
            hit = {j for _i, j in pairs}
            found, inv, true = (
                found + len(hit),
                inv + len(s["spans"]) - len(hit),
                true + len(r["true"]),
            )
            given += bool(len(s["spans"]))
            for j, x in enumerate(d["detect"]):
                if x >= DETECTABLE:
                    det_n, det_found = det_n + 1, det_found + (j in hit)
                else:
                    und_n, und_found = und_n + 1, und_found + (j in hit)
            told.append(d["told_post"])
            got.append(s["err"])
            widened += d["sigma"] > 1.0 or "share" in d
        t, g = np.array(told), np.array(got)
        err[name] = {"told": t, "system": g}
        out["by"][name] = {
            "found": found, "true": true, "invented": inv, "given_a_turn": given / len(periods),
            "detectable": det_n, "detectable_found": det_found,
            "undetectable": und_n, "undetectable_found": und_found,
            "acted": widened / len(periods),
            "told_median": np.median(t, axis=0).tolist(),
            "system_median": np.median(g, axis=0).tolist(),
            "system_over_told": paired_ratio(g[:, 0], t[:, 0]),
        }  # fmt: skip
    for a, b in (("wide", "white"), ("wide", "oracle"), ("plain", "wide"), ("white", "oracle")):
        if a in err and b in err:
            for what in ("told", "system"):
                out["pairs"][f"{what}: {a} / {b}"] = {
                    q: paired_ratio(err[a][what][:, j], err[b][what][:, j])
                    for j, q in enumerate(("range", "course", "speed"))
                }
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    data: dict[str, list[dict[str, Any]]] = {}
    for f in sorted(Path(a.shards).glob("*.json")):
        z = json.loads(f.read_text())
        if "periods" in z and z["periods"] and "by" in z["periods"][0]:
            data.setdefault(z["split"], []).extend(z["periods"])
    res = {k: read(v) for k, v in data.items()}
    lines = ["# Drifting bearing errors and the leg splitter: development readings", ""]
    for k, v in res.items():
        lines += [f"## {k}: {v['periods']} periods", "",
                  "| errors treated as | acted on | told: range % | splitter: range % | course ° | "
                  "found | invented | periods given a turn | detectable found | others found |",
                  "|---|---|---|---|---|---|---|---|---|---|"]  # fmt: skip
        for n, x in v["by"].items():
            lines.append(
                f"| {n} | {x['acted']:.2f} | {100 * x['told_median'][0]:.1f} | "
                f"{100 * x['system_median'][0]:.1f} | {x['system_median'][1]:.1f} | "
                f"{x['found']} of {x['true']} | {x['invented']} | {x['given_a_turn']:.2f} | "
                f"{x['detectable_found']} of {x['detectable']} | "
                f"{x['undetectable_found']} of {x['undetectable']} |"
            )
        lines += ["", "| first ÷ second (above 1: the second is better) | range | median | "
                  "better / 2x better / 2x worse | course | speed |", "|---|---|---|---|---|---|"]  # fmt: skip
        for n, p in v["pairs"].items():
            r = p["range"]
            lines.append(
                f"| {n} | {r['ratio']:.2f} [{r['lo']:.3f}, {r['hi']:.3f}] | "
                f"{r['median_unit_ratio']:.2f} | {r['share_better']:.2f} / "
                f"{r['share_2x_better']:.2f} / {r['share_2x_worse']:.2f} | "
                f"{p['course']['ratio']:.2f} [{p['course']['lo']:.3f}, {p['course']['hi']:.3f}] | "
                f"{p['speed']['ratio']:.2f} [{p['speed']['lo']:.3f}, {p['speed']['hi']:.3f}] |"
            )
        lines.append("")
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "summary.json").write_text(json.dumps(res, indent=1))
    (out / "tables.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
