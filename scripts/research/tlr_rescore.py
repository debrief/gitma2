"""Spec 045: re-read a ``run12`` record (its ``<split>.errors.npz`` and ``<split>.periods.json``)
at each system's own declaration fixed by a tuning record, without the shards.

uv run python scripts/research/tlr_rescore.py <record>/ <tuning record>/summary.json <out>/

Writes ``<out>/summary.json`` in ``tma2-tlscore``'s run12 form: this record's own tuning is kept
(as a label), the own declarations are the tuning record's, and the choice of ``ctl-robust``
follows the plan's rule. Split metadata (digests, seeds, commits) are copied from the record's
summary.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import numpy as np

from tma2.data.provenance import read_git_provenance
from tma2.timelate.study12 import choose, study_split12, tune


def main(record: str, tuning: str, out_dir: str) -> int:
    g = read_git_provenance()
    root, out = Path(record), Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    s = json.loads((root / "summary.json").read_text())
    plan = json.loads(Path(s["plan"]).read_text())
    systems = list(plan["variants"])
    data: dict[str, tuple[dict[str, np.ndarray], list[dict[str, Any]]]] = {}
    for split in s["splits"]:
        z = np.load(root / f"{split}.errors.npz")
        data[split] = (
            {k: z[k] for k in z.files},
            json.loads((root / f"{split}.periods.json").read_text()),
        )
    source = json.loads(Path(tuning).read_text())
    tuned = source["tuning"]["chosen"]
    reading = {}
    for split, (arr, recs) in data.items():
        r = study_split12(arr, recs, systems, tuned)
        for k in (
            "dataset_digest",
            "seed",
            "search_code_sha256",
            "git_commit",
            "git_dirty",
            "condition",
        ):
            r[k] = s["splits"][split].get(k)
        reading[split] = r
    summary = {
        "plan": s["plan"],
        "plan_sha256": s["plan_sha256"],
        "scorer_git_commit": g.commit,
        "scorer_git_dirty": g.dirty,
        "rescored_from": {"record": record, "summary_scorer_commit": s.get("scorer_git_commit")},
        "seeds": s.get("seeds"),
        "tuning": tune(data, systems),
        "tuned_from": {"file": tuning, "seed": source.get("seeds")},
        "choice": choose(reading, systems),
        "splits": reading,
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    print("choice:", json.dumps(summary["choice"]["chosen"]))
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
