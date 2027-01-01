"""Danish Maritime Authority AIS reports as NOAA-shaped rows (Danish tracks check, 2027-01-01).

Reads one daily file of the Authority's archive (CSV with a header: ``Timestamp``, ``Type of
mobile``, ``MMSI``, ``Latitude``, ``Longitude``, …, ``Ship type``, …) from a stream and writes
rows in the column layout of NOAA's Nationwide AIS, so ``tma2.real.ais`` and ``tma2.real.track``
read them unchanged. Three things are done on the way, and nothing else:

- only ship transponders are kept (``Class A`` and ``Class B``; no base stations, aids to
  navigation or aircraft), with a valid position;
- the ship type, a word in this archive, becomes the AIS type code NOAA carries;
- reports are thinned to at most one a minute per vessel. NOAA's files hold about one report a
  minute of a vessel under way, this archive every few seconds: without thinning the two pools
  would give the track smoother different data.

Names, call signs and IMO numbers are dropped. Standard library only, so a CI step needs no
environment. Contains data from the Danish Maritime Authority that is used in accordance with
the conditions for the use of Danish public data.
"""

from __future__ import annotations

import csv
import datetime as dt
import io
import sys
from collections.abc import Iterable, Iterator

NOAA_HEADER = (
    "mmsi,base_date_time,longitude,latitude,sog,cog,heading,vessel_name,imo,call_sign,"
    "vessel_type,status,length,width,draft,cargo,transceiver"
)
# the first AIS type code of each kind; "Undefined" is 0, as NOAA carries an unstated type
TYPE_CODES = {
    "wig": 20,
    "fishing": 30,
    "towing": 31,
    "towing long/wide": 32,
    "dredging": 33,
    "diving": 34,
    "military": 35,
    "sailing": 36,
    "pleasure": 37,
    "hsc": 40,
    "pilot": 50,
    "sar": 51,
    "tug": 52,
    "port tender": 53,
    "anti-pollution": 54,
    "law enforcement": 55,
    "medical": 58,
    "not party to conflict": 59,
    "passenger": 60,
    "cargo": 70,
    "tanker": 80,
    "other": 90,
    "undefined": 0,
    "reserved": 0,
    "spare 1": 0,
    "spare 2": 0,
}
MOBILE = {"class a": "A", "class b": "B"}
MIN_SPACING_S = 60.0


def type_code(word: str) -> str:
    """The AIS type code of the archive's ship-type word, or '' when it states none."""
    c = TYPE_CODES.get(word.strip().lower())
    return "" if c is None else str(c)


def convert(lines: Iterable[str], spacing_s: float = MIN_SPACING_S) -> Iterator[str]:
    """NOAA-shaped CSV lines (header first, each with its newline) of one archive file."""
    rd = csv.reader(lines)
    header = next(rd)
    ix = {c.strip().lstrip("#").strip().lower(): i for i, c in enumerate(header)}
    k_t, k_mob, k_m = ix["timestamp"], ix["type of mobile"], ix["mmsi"]
    k_lat, k_lon, k_sog, k_cog = ix["latitude"], ix["longitude"], ix["sog"], ix["cog"]
    k_head, k_type = ix["heading"], ix["ship type"]
    k_len, k_wid, k_dr = ix["length"], ix["width"], ix["draught"]
    k_nav = ix["navigational status"]
    need = max(k_t, k_mob, k_m, k_lat, k_lon, k_sog, k_cog, k_head, k_type, k_len, k_wid, k_dr)
    need = max(need, k_nav)
    last: dict[str, float] = {}
    out = io.StringIO()
    wr = csv.writer(out, lineterminator="\n")
    yield NOAA_HEADER + "\n"
    for f in rd:
        if len(f) <= need:
            continue
        tr = MOBILE.get(f[k_mob].strip().lower())
        if tr is None:
            continue
        try:
            when = dt.datetime.strptime(f[k_t].strip(), "%d/%m/%Y %H:%M:%S")
            lat, lon = float(f[k_lat]), float(f[k_lon])
        except ValueError:
            continue
        if not (-90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0):
            continue
        m = f[k_m].strip()
        t = when.timestamp()
        if m in last and 0.0 <= t - last[m] < spacing_s:
            continue
        last[m] = t
        wr.writerow(
            [m, when.strftime("%Y-%m-%d %H:%M:%S"), f[k_lon].strip(), f[k_lat].strip(),
             f[k_sog].strip(), f[k_cog].strip(), f[k_head].strip(), "", "", "",
             type_code(f[k_type]), f[k_nav].strip(), f[k_len].strip(), f[k_wid].strip(),
             f[k_dr].strip(), "", tr]
        )  # fmt: skip
        yield out.getvalue()
        out.seek(0)
        out.truncate()


def main() -> None:
    inp = io.TextIOWrapper(sys.stdin.buffer, encoding="utf-8", errors="replace", newline="")
    w = sys.stdout
    for line in convert(inp):
        w.write(line)


if __name__ == "__main__":
    main()
