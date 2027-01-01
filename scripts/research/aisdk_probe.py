"""Danish tracks check: what one daily file of the Danish Maritime Authority's AIS archive holds.

    unzip -p aisdk-<day>.zip | python3 scripts/research/aisdk_probe.py

Prints the header, counts by kind of transponder and ship type, the time span and the spacing of
reports of vessels under way. No row is printed: nothing that names a vessel leaves the job.
"""

from __future__ import annotations

import collections
import csv
import datetime as dt
import io
import sys

inp = io.TextIOWrapper(sys.stdin.buffer, encoding="utf-8", errors="replace", newline="")
rd = csv.reader(inp)
header = next(rd)
print("header:", header)
ix = {c.strip().lstrip("#").strip().lower(): i for i, c in enumerate(header)}
mob: collections.Counter[str] = collections.Counter()
typ: collections.Counter[str] = collections.Counter()
nav: collections.Counter[str] = collections.Counter()
last: dict[str, float] = {}
gaps: list[float] = []
first = lastt = ""
n = bad = under = 0
ordered = True
prev = 0.0
for f in rd:
    n += 1
    try:
        m = f[ix["mmsi"]]
        ts = f[ix["timestamp"]]
        mob[f[ix["type of mobile"]]] += 1
        if n == 1:
            first = ts
        lastt = ts
        t = dt.datetime.strptime(ts, "%d/%m/%Y %H:%M:%S").timestamp()
        if t < prev:
            ordered = False
        prev = t
        if f[ix["type of mobile"]] != "Class A":
            continue
        sog = float(f[ix["sog"]] or "nan")
        if sog >= 3.0:
            under += 1
            if m in last and len(gaps) < 2_000_000:
                gaps.append(t - last[m])
            last[m] = t
            typ[f[ix["ship type"]]] += 1
            nav[f[ix["navigational status"]]] += 1
    except (ValueError, IndexError, KeyError) as e:
        bad += 1
        if bad <= 3:
            print("bad row:", type(e).__name__, len(f))
print("rows", n, "bad", bad, "class A under way", under, "vessels under way", len(last))
print("first", first, "last", lastt, "time ordered", ordered)
print("type of mobile:", mob.most_common())
print("ship type (class A, under way, reports):", typ.most_common())
print("navigational status:", nav.most_common(8))
gaps.sort()
if gaps:
    print(
        "spacing quantiles 5/25/50/75/95:",
        [gaps[int(len(gaps) * q)] for q in (0.05, 0.25, 0.5, 0.75, 0.95)],
    )
