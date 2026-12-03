"""Spec 049 T005: the committed raw AIS subset matches its manifest and selection."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
AIS = ROOT / "real" / "ais"


def test_manifest_digests_and_selection() -> None:
    man = json.loads((AIS / "manifest.json").read_text())
    sel = json.loads((ROOT / "configs" / "real" / "selection.json").read_text())
    assert json.loads((AIS / "selection.json").read_text()) == sel
    assert sorted(d["day"] for d in man["days"]) == sorted(sel["days"])
    for d in man["days"]:
        f = AIS / f"{d['day']}.csv.gz"
        assert hashlib.sha256(f.read_bytes()).hexdigest() == d["out_sha256"]
        assert len(d["source_sha256"]) == 64
        assert sum(d["chosen_by_class"].values()) <= len(sel["classes"]) * sel["per_class"]
