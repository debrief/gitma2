"""Spec 041: scoring plans for the hardened cut control through the standard scorer.

    uv run python scripts/research/hc_plan.py check    # spent seed 374
    uv run python scripts/research/hc_plan.py test     # fresh seed 375

Writes configs/headroom/hc-<stage>-man.json (manoeuvring engagements) and hc-<stage>-held.json
(held course) from configs/hc/protocol.json's ``registered`` block. Push `headroom/<name>`.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=("check", "test"))
    a = ap.parse_args()
    proto = json.loads((ROOT / "configs/hc/protocol.json").read_text())
    reg, st = proto["registered"], proto["stages"][a.stage]
    base = json.loads((ROOT / "configs/headroom/sl-e3-test.json").read_text())
    keep = {r["name"]: r for r in base["runs"]}
    hard = {"margin": reg["margin"], "quiet": reg["quiet"], "gate": reg["gate"]}
    cuts = [
        {"kind": "cut", "name": "cut-ctl"},
        {"kind": "cut", "name": "cut-hard", "cut": hard},
        {"kind": "cut", "name": "cut-hard-warm", "cut": {**hard, "search": {"warm": True}}},
    ]
    names = [c["name"] for c in cuts]
    common = {k: base[k] for k in ("plan", "conditions_file", "split", "data_split", "start",
                                   "segments_cache", "imm", "ekf")}  # fmt: skip
    for kind in ("man", "held"):
        blk = st[kind]
        n, size = int(blk["ordinals"]), int(blk["shard_size"])
        plan = {
            "description": f"Spec 041 ({a.stage}, {kind}): the hardened cut control "
            f"{json.dumps(hard)} beside the unhardened one, seed {st['seed']}. Written by "
            "scripts/research/hc_plan.py from configs/hc/protocol.json.",
            "stage": a.stage, **common,
            "ranges": blk["ranges"], "seed": st["seed"], "count": blk["count"],
            "ordinals": n, "shards": -(-n // size), "shard_size": size,
            "conditions": blk["conditions"],
            "runs": [keep["c2"], keep["c2-robust"], keep["c2-edit"], keep["T0"], *cuts],
            "checkpoints": base["checkpoints"], "interval_scale": base["interval_scale"],
            "decomp": {
                "comparator": "c2-robust", "regressors": base["decomp"]["regressors"],
                "hardened": ["c2-edit", *names], "true": "T0", "segments": "c2",
                "pairs": [[x, "T0"] for x in ("c2-robust", "c2-edit", *names)]
                + [["cut-hard", "cut-ctl"], ["cut-hard-warm", "cut-hard"],
                   ["c2-robust", "cut-hard"]],
            },
        }  # fmt: skip
        if kind == "held":  # no manoeuvres to decompose; the systems that declare, only
            for k in ("checkpoints", "interval_scale", "decomp"):
                plan.pop(k)
            plan["runs"] = [keep["c2"], keep["c2-edit"], *cuts]
        out = ROOT / f"configs/headroom/hc-{a.stage}-{kind}.json"
        out.write_text(json.dumps(plan, indent=2) + "\n")
        print(out, len(plan["runs"]), "runs", plan["conditions"], plan["shards"], "shards")


if __name__ == "__main__":
    main()
