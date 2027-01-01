"""The Danish archive's rows as NOAA-shaped rows (Danish tracks check)."""

from __future__ import annotations

import csv

from tma2.real.ais import select
from tma2.real.aisdk import NOAA_HEADER, convert, type_code

HEAD = (
    "# Timestamp,Type of mobile,MMSI,Latitude,Longitude,Navigational status,ROT,SOG,COG,"
    "Heading,IMO,Callsign,Name,Ship type,Cargo type,Width,Length,"
    "Type of position fixing device,Draught,Destination,ETA,Data source type,A,B,C,D\n"
)


def row(t: str, mob: str, mmsi: str, lat: str, lon: str, typ: str = "Cargo") -> str:
    return (
        f"01/06/2025 {t},{mob},{mmsi},{lat},{lon},Under way using engine,0.0,10.5,90.0,91,"
        f'9000001,OXYZ,"A, SHIP",{typ},,20,120,GPS,6.1,SOMEWHERE,,AIS,1,2,3,4\n'
    )


def test_types() -> None:
    assert type_code("Cargo") == "70"
    assert type_code(" tanker ") == "80"
    assert type_code("Undefined") == "0"
    assert type_code("") == ""
    assert type_code("no such kind") == ""


def test_convert_keeps_ships_thins_and_drops_names() -> None:
    lines = [
        HEAD,
        row("00:00:00", "Class A", "219000001", "55.5", "10.5"),
        row("00:00:06", "Class A", "219000001", "55.5", "10.5001"),  # under a minute: dropped
        row("00:00:10", "Base Station", "2190001", "55.0", "10.0"),
        row("00:00:20", "Class B", "219000002", "56.0", "11.0", "Fishing"),
        row("00:00:30", "Class A", "219000003", "91.0", "181.0"),  # no position
        row("00:01:00", "Class A", "219000001", "55.5", "10.51"),
        "garbage\n",
    ]
    out = list(convert(lines))
    assert out[0] == NOAA_HEADER + "\n"
    rows = list(csv.DictReader(out))
    assert [(r["mmsi"], r["base_date_time"]) for r in rows] == [
        ("219000001", "2025-06-01 00:00:00"),
        ("219000002", "2025-06-01 00:00:20"),
        ("219000001", "2025-06-01 00:01:00"),
    ]
    assert rows[0]["vessel_type"] == "70" and rows[1]["vessel_type"] == "30"
    assert rows[0]["transceiver"] == "A" and rows[1]["transceiver"] == "B"
    assert rows[0]["longitude"] == "10.5" and rows[0]["latitude"] == "55.5"
    assert rows[0]["sog"] == "10.5" and rows[0]["length"] == "120"
    assert all(r["vessel_name"] == r["imo"] == r["call_sign"] == "" for r in rows)
    assert "SHIP" not in "".join(out)


def test_converted_rows_pass_the_selection() -> None:
    lines = [HEAD] + [
        row(f"{m // 60:02d}:{m % 60:02d}:00", "Class A", "219000001", "55.5", f"{10 + m / 1e3}")
        for m in range(130)
    ]
    cfg = {
        "salt": "t", "split_shares": {"test": 1}, "underway_sog_kn": 3.0,
        "min_underway_reports": 120, "per_class": 2,
        "classes": {"cargo": {"types": [[70, 79]]}, "other": {"min_length_m": 20}},
    }  # fmt: skip
    _, kept, summary = select(convert(lines), "2025-06-01", cfg)
    assert len(kept) == 130 and summary["chosen_by_class"] == {"cargo": 1, "other": 0}
