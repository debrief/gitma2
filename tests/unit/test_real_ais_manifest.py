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


def test_stride_picks_every_kth_period() -> None:
    from tma2.real.split import track_periods

    whole = track_periods("development", 0, 9)
    strided = track_periods("development", 0, 3, stride=3)
    assert [k for k, _ in strided] == [0, 1, 2]
    by = {k: p for k, p in whole}
    for k, p in strided:
        assert p.key == by[3 * k].key and p.t0 == by[3 * k].t0
