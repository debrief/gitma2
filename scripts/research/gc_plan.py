"""Spec 042: the quoted run's files from configs/gc/protocol.json's ``registered`` block.

    uv run python scripts/research/gc_plan.py

Writes the path runs (``sl/<name>``, tool hcut: one search an estimate, every declaration read
from it afterwards) and the plans for the systems beside (``headroom/<name>``):

* configs/sl/runs/gc-test-held.json     held course, six conditions
* configs/sl/runs/gc-test-man-a.json    manoeuvring, clean and primary (the decided pair)
* configs/sl/runs/gc-test-man-b.json    manoeuvring, the other four conditions
* configs/headroom/gc-test-man.json     T0, C″-robust, C edited, the regressors and the three
                                        cut controls through the standard scorer (clean, primary)
* configs/headroom/gc-test-held.json    C″ and C edited on held course, six conditions
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main() -> None:
    proto = json.loads((ROOT / "configs/gc/protocol.json").read_text())
    reg, seed, cf = proto["registered"], proto["test_seed"], proto["conditions_file"]
    prim = proto["primary"]
    pair = ["off", prim]
    rest = [c for c in proto["conditions"] if c not in pair]
    paths = {"tool": "hcut", "seed": seed, "data_split": "train",
             "heldout": "configs/man2-heldout.json", "start": 0, "conditions_file": cf,
             "variants": {"full": {}}}  # fmt: skip
    man = {"count": 1500, "ranges": "configs/man2-ranges.json", "shard_size": 40}
    held = {"count": 900, "ranges": "configs/regress/held-course-ranges.json", "shard_size": 50}
    runs = {
        "gc-test-held": {**paths, **held, "conditions": proto["conditions"], "ordinals": 300},
        "gc-test-man-a": {**paths, **man, "conditions": pair, "ordinals": 500},
        "gc-test-man-b": {**paths, **man, "conditions": rest, "ordinals": 300},
    }
    for name, run in runs.items():
        out = ROOT / f"configs/sl/runs/{name}.json"
        out.write_text(json.dumps(run, indent=1) + "\n")
        print(out, run["conditions"], run["ordinals"])
    base = json.loads((ROOT / "configs/headroom/hc-test-man.json").read_text())
    keep = {r["name"]: r for r in base["runs"]}
    hard = proto["controls"]["cut-hard"]
    cuts = [{"kind": "cut", "name": "cut-ctl"},
            {"kind": "cut", "name": "cut-hard", "cut": {**hard, "gate": None}},
            {"kind": "cut", "name": "cut-gate", "cut": {"follow": reg}}]  # fmt: skip
    names = [c["name"] for c in cuts]
    common = {k: base[k] for k in ("plan", "split", "data_split", "start", "segments_cache",
                                   "imm", "ekf")}  # fmt: skip
    plan = {
        "description": f"Spec 042 (test, manoeuvring): the systems beside the gated cut control "
        f"{json.dumps(reg)}, seed {seed}. Written by scripts/research/gc_plan.py.",
        **common, "conditions_file": cf, "ranges": man["ranges"], "seed": seed, "count": 1500,
        "ordinals": 500, "shards": 25, "shard_size": 20, "conditions": pair,
        "runs": [keep["c2"], keep["c2-robust"], keep["c2-edit"], keep["T0"], *cuts],
        "checkpoints": base["checkpoints"], "interval_scale": base["interval_scale"],
        "decomp": {
            "comparator": "c2-robust", "regressors": base["decomp"]["regressors"],
            "hardened": ["c2-edit", *names], "true": "T0", "segments": "c2",
            "pairs": [[x, "T0"] for x in ("c2-robust", "c2-edit", *names)]
            + [["cut-gate", "cut-ctl"], ["cut-gate", "cut-hard"], ["c2-robust", "cut-gate"],
               ["c2-edit", "cut-gate"]],
        },
    }  # fmt: skip
    hp = {
        "description": f"Spec 042 (test, held course): C″ and C with edited bearings beside the "
        f"cut controls' paths, seed {seed}. Written by scripts/research/gc_plan.py.",
        **common, "conditions_file": cf, "ranges": held["ranges"], "seed": seed, "count": 900,
        "ordinals": 300, "shards": 6, "shard_size": 50, "conditions": proto["conditions"],
        "runs": [keep["c2"], keep["c2-edit"]],
    }  # fmt: skip
    for name, p in (("gc-test-man", plan), ("gc-test-held", hp)):
        out = ROOT / f"configs/headroom/{name}.json"
        out.write_text(json.dumps(p, indent=2) + "\n")
        print(out, [r["name"] for r in p["runs"]], p["conditions"], p["shards"], "shards")


if __name__ == "__main__":
    main()
