"""Spec 040: write E3's scoring plans (oracle variants of the true structure), one per stage.

    uv run python scripts/research/sl_plan.py dev      # spent seed 321
    uv run python scripts/research/sl_plan.py test     # the quoted run, fresh seed 374

Plans go to configs/headroom/sl-e3-<stage>.json; push `headroom/sl-e3-<stage>` to run one.
Settings come from configs/sl/protocol.json; checkpoints from spec 038's protocol. T-det (the
detectable-only variants) needs E1's omission costs and is added when the protocol names them.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
FT = ["ft-s1", "ft-s2", "ft-s3"]


def runs_for(proto: dict[str, Any], stage: str) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    bounds = {"ranges": proto["ranges"], "tol": proto["bounds_tol"]}
    runs: list[dict[str, Any]] = [
        {"kind": "nominal", "segmentation": "c2", "name": "c2", "dump": True},
        {"kind": "robust", "segmentation": "c2", "name": "c2-robust"},
        {
            "kind": "robust",
            "segmentation": "c2",
            "name": "c2-edit",
            "edit": {"wild": True},
            "dump": True,
        },
        {"kind": "cut", "name": "cut-ctl"},
        {"kind": "robust", "name": "T0"},
        {"kind": "nominal", "name": "T0-plain"},
        {"kind": "bounded", "name": "T-bounds", "bounds": bounds},
    ]
    variants: list[str] = ["T-bounds"]
    soft = None
    if proto.get("bounds_tol_soft"):  # the stiff penalty traps the solve (E3 development)
        soft = {"ranges": proto["ranges"], "tol": proto["bounds_tol_soft"]}
        runs.append({"kind": "bounded", "name": "T-bounds-soft", "bounds": soft})
        variants.append("T-bounds-soft")
    for s in proto["shifts_s"]:
        n = f"T-shift{s:+d}"
        runs.append({"kind": "robust", "name": n, "truth_variant": {"shift_s": s}})
        variants.append(n)
    for ln in proto["lengths_s"]:
        n = f"T-len{ln}"
        runs.append({"kind": "robust", "name": n, "truth_variant": {"len_s": ln}})
        variants.append(n)
    for sd in proto["jitters_s"]:
        n = f"T-jitter{sd}"
        tv = {"jitter_s": sd, "seed": proto["jitter_seed"]}
        runs.append({"kind": "robust", "name": n, "truth_variant": tv})
        variants.append(n)
    det = (proto.get("detectable") or {}).get(stage)
    if det:  # changes whose omission cost reaches the condition's threshold (costs by sl_costs.py)
        for cond in det["thresholds"]:
            tv = {"min_cost": 1.0, "costs": f"configs/sl/costs-{stage}-{cond}.json"}
            runs.append(
                {"kind": "robust", "name": "T-det", "truth_variant": tv, "conditions": [cond]}
            )
            runs.append(
                {"kind": "bounded", "name": "T-det-bounds", "bounds": soft or bounds,
                 "truth_variant": tv, "conditions": [cond]}
            )  # fmt: skip
        variants += ["T-det", "T-det-bounds"]
    pairs = [[v, "T0"] for v in variants]
    pairs += [[n, "T0"] for n in ("c2-robust", "c2-edit", "cut-ctl", "one_leg")]
    pairs += [["T0", "fine_tuned"], ["T-bounds", "fine_tuned"], ["c2-robust", "cut-ctl"]]
    names = {r["name"] for r in runs} | {"one_leg", "fine_tuned"}
    assert all(c in names and y in names for c, y in pairs)
    decomp = {
        "comparator": "c2-robust",
        "regressors": FT,
        "hardened": ["c2-edit", "cut-ctl", *variants],
        "true": "T0",
        "segments": "c2",
        "pairs": pairs,
    }
    return runs, decomp


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=("dev", "test"))
    a = ap.parse_args()
    proto = json.loads((ROOT / "configs/sl/protocol.json").read_text())
    gd = json.loads((ROOT / "configs/gd/protocol.json").read_text())
    st = proto["stages"][a.stage]
    runs, decomp = runs_for(proto, a.stage)
    n, size = int(st["ordinals"]), int(proto["shard_size"])
    plan = {
        "description": f"Spec 040 E3 ({a.stage}): oracle variants of the true structure, seed "
        f"{st['seed']}, the first {n} sigma = 1 deg engagements per condition. Written by "
        "scripts/research/sl_plan.py from configs/sl/protocol.json.",
        "stage": a.stage,
        "plan": gd["gate_h_plan"],
        "conditions_file": gd["conditions_file"],
        "ranges": proto["ranges"],
        "split": "tuning",
        "seed": st["seed"],
        "count": st["count"],
        "data_split": "train",
        "start": 0,
        "ordinals": n,
        "shards": -(-n // size),
        "shard_size": size,
        "segments_cache": True,
        "conditions": st["conditions"],
        "runs": runs,
        "imm": gd["imm"],
        "ekf": gd["ekf"],
        "checkpoints": [c for c in gd["checkpoints"] if c["name"] in FT],
        "interval_scale": gd["interval_scale"],
        "decomp": {**decomp, "split": "in"},
    }
    out = ROOT / f"configs/headroom/sl-e3-{a.stage}.json"
    out.write_text(json.dumps(plan, indent=2) + "\n")
    print(out.relative_to(ROOT), len(runs), "runs", st["conditions"])


if __name__ == "__main__":
    main()
