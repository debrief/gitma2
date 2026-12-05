"""Spec 049 T003: the AIS day selector."""

from __future__ import annotations

import gzip
import io
import json
import sys
from pathlib import Path
from typing import Any

from tma2.real import ais

HEADER = (
    "mmsi,base_date_time,longitude,latitude,sog,cog,heading,vessel_name,imo,call_sign,"
    "vessel_type,status,length,width,draft,cargo,transceiver\r\n"
)


def _cfg(per_class: int = 2) -> dict[str, Any]:
    return {
        "salt": "t",
        "split_shares": {"development": 1},
        "underway_sog_kn": 3.0,
        "min_underway_reports": 3,
        "per_class": per_class,
        "classes": {
            "cargo": {"types": [[70, 79]]},
            "fishing": {"types": [[30, 30]]},
            "other": {"min_length_m": 20},
        },
    }


def _rows(mmsi: int, n: int, sog: float, vtype: str, length: str = "100") -> list[str]:
    return [
        f"{mmsi},2025-01-01 00:{i:02d}:00,-70.0,40.0,{sog},90.0,90,NAME,,CS,"
        f"{vtype},0,{length},20,,,A\r\n"
        for i in range(n)
    ]


def _lines() -> list[str]:
    out = [HEADER]
    out += _rows(1, 5, 10.0, "70")  # cargo, eligible
    out += _rows(2, 5, 10.0, "71")  # cargo, eligible
    out += _rows(3, 5, 10.0, "75")  # cargo, eligible
    out += _rows(4, 5, 1.0, "70")  # cargo, not underway
    out += _rows(5, 5, 10.0, "30")  # fishing
    out += _rows(6, 5, 10.0, "52", "10")  # other but too short
    out += _rows(7, 5, 10.0, "52", "30")  # other
    return out


def test_select_classes_and_counts() -> None:
    header, kept, s = ais.select(_lines(), "2025-01-01", _cfg())
    assert header == HEADER
    assert s["chosen_by_class"] == {"cargo": 2, "fishing": 1, "other": 1}
    assert s["eligible"] == 5
    mm = {line.split(",")[0] for line in kept}
    assert "4" not in mm and "6" not in mm and "5" in mm and "7" in mm
    assert len(kept) == 4 * 5  # whole vessels, raw lines unaltered
    assert all(line in _lines() for line in kept)


def test_select_is_deterministic_and_order_free() -> None:
    a = ais.select(_lines(), "2025-01-01", _cfg())[1]
    lines = _lines()
    b = ais.select([lines[0]] + lines[:0:-1], "2025-01-01", _cfg())[1]
    assert sorted(a) == sorted(b)
    assert a == ais.select(_lines(), "2025-01-01", _cfg())[1]


def test_split_of_respects_shares() -> None:
    sh: dict[str, float] = {"a": 1.0, "b": 1.0, "c": 2.0}
    names = [ais.split_of("s", str(i), sh) for i in range(4000)]
    assert abs(names.count("c") / 4000 - 0.5) < 0.03
    assert abs(names.count("a") / 4000 - 0.25) < 0.03


def test_main_writes_gzip_and_summary(tmp_path: Path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    cfg = tmp_path / "c.json"
    cfg.write_text(json.dumps(_cfg(per_class=1)))
    raw = "".join(_lines()).encode()
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(raw)))
    out, summ = tmp_path / "d.csv.gz", tmp_path / "d.json"
    ais.main(
        ["--config", str(cfg), "--day", "2025-01-01", "--out", str(out), "--summary", str(summ)]
    )
    text = gzip.decompress(out.read_bytes()).decode()
    assert text.startswith(HEADER)
    s = json.loads(summ.read_text())
    assert s["rows_kept"] == text.count("\n") - 1
    assert len(s["out_sha256"]) == 64


def test_a_vessel_rule_keeps_only_its_bucket() -> None:
    """Spec 052's fresh pool: vessels must hash to spec 049's test bucket, whatever the day."""
    shares: dict[str, float] = {"development": 1, "validation": 1, "test": 2}
    cfg = {
        **_cfg(per_class=10),
        "salt": "fresh",
        "split_shares": {"validation": 1, "test": 3},
        "vessel_rule": {"salt": "old", "shares": shares, "bucket": "test"},
    }
    _h, kept, s = ais.select(_lines(), "2025-01-01", cfg)
    mm = {line.split(",")[0] for line in kept}
    want = {m for m in ("1", "2", "3", "5", "7") if ais.split_of("old:mmsi", m, shares) == "test"}
    assert mm == want
    assert s["eligible"] == len(want)
    assert ais.vessel_split("1", _cfg()) == ais.split_of("t:mmsi", "1", {"development": 1.0})
