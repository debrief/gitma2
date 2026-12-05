"""Selection of public-domain AIS reports (spec 049, task T003).

Reads one day of NOAA OCM Nationwide AIS (CSV, header row) from a stream and keeps the raw rows
of a reproducible draw of vessels: per class, the eligible vessels of the day's split ranked by
a hash of (salt, day, mmsi), the first ``per_class`` of them. Nothing about a track's shape
enters the choice: eligibility counts reports underway, and the rank is a hash. Standard library
only, so the CI step needs no environment.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import io
import json
import sys
from collections import defaultdict
from collections.abc import Iterable
from pathlib import Path
from typing import Any, TextIO

KNOT = 0.514444


def unit_hash(*parts: object) -> float:
    """A number in [0, 1) from SHA-256 of the parts joined by '|'."""
    h = hashlib.sha256("|".join(str(p) for p in parts).encode()).digest()
    return int.from_bytes(h[:8], "big") / 2.0**64


def split_of(salt: str, key: str, shares: dict[str, float]) -> str:
    """The split a key (a day or an MMSI) belongs to, by cumulative shares in the given order."""
    u = unit_hash(salt, key)
    acc = 0.0
    names = list(shares)
    total = sum(shares.values())
    for n in names:
        acc += shares[n] / total
        if u < acc:
            return n
    return names[-1]


def vessel_split(mmsi: str, cfg: dict[str, Any]) -> str:
    """The split an MMSI belongs to. Spec 049: by the selection's own salt and shares (a vessel
    must match its day's split). Spec 052's fresh pool names ``vessel_rule`` (spec 049's salt
    and shares, and the one bucket its vessels must hash to), so no vessel of spec 049's
    development or validation splits can enter it."""
    rule = cfg.get("vessel_rule")
    if rule:
        return split_of(rule["salt"] + ":mmsi", mmsi, rule["shares"])
    return split_of(cfg["salt"] + ":mmsi", mmsi, cfg["split_shares"])


def vessel_class(vessel_type: str, length: str, classes: dict[str, Any]) -> str | None:
    """Class name for a vessel type code, or None. ``other`` needs a stated length."""
    try:
        t = int(float(vessel_type))
    except ValueError:
        return None
    for name, c in classes.items():
        if name == "other":
            continue
        if any(lo <= t <= hi for lo, hi in c["types"]):
            return name
    if "other" in classes:
        try:
            ln = float(length)
        except ValueError:
            return None
        if ln >= float(classes["other"]["min_length_m"]):
            return "other"
    return None


def select(
    lines: Iterable[str], day: str, cfg: dict[str, Any]
) -> tuple[str, list[str], dict[str, Any]]:
    """(header, kept raw lines, summary). ``lines`` includes the header and keeps line endings."""
    it = iter(lines)
    header = next(it)
    cols = next(csv.reader([header]))
    ix = {c.strip().lower(): i for i, c in enumerate(cols)}
    k_mmsi, k_sog = ix["mmsi"], ix["sog"]
    k_type, k_len = ix["vessel_type"], ix["length"]
    salt = cfg["salt"]
    shares = cfg["split_shares"]
    day_split = split_of(salt + ":day", day, shares)
    min_sog = float(cfg["underway_sog_kn"])
    rows: dict[str, list[str]] = defaultdict(list)
    underway: dict[str, int] = defaultdict(int)
    vtype: dict[str, tuple[str, str]] = {}
    n_in = 0
    for line in it:
        n_in += 1
        f = next(csv.reader([line]))
        if len(f) <= max(k_mmsi, k_sog, k_type, k_len):
            continue
        m = f[k_mmsi]
        rows[m].append(line)
        if f[k_type] or f[k_len]:
            vtype[m] = (
                f[k_type] or vtype.get(m, ("", ""))[0],
                f[k_len] or vtype.get(m, ("", ""))[1],
            )
        try:
            if float(f[k_sog]) >= min_sog:
                underway[m] += 1
        except ValueError:
            pass
    by_class: dict[str, list[tuple[float, str]]] = defaultdict(list)
    eligible = 0
    for m, n in underway.items():
        if n < int(cfg["min_underway_reports"]):
            continue
        if vessel_split(m, cfg) != (cfg.get("vessel_rule") or {}).get("bucket", day_split):
            continue
        cls = vessel_class(*vtype.get(m, ("", "")), cfg["classes"])
        if cls is None:
            continue
        eligible += 1
        by_class[cls].append((unit_hash(salt, day, m), m))
    kept: list[str] = []
    chosen: dict[str, int] = {}
    for cls in cfg["classes"]:
        pick = sorted(by_class.get(cls, []))[: int(cfg["per_class"])]
        chosen[cls] = len(pick)
        for _, m in sorted(pick, key=lambda p: p[1]):
            kept.extend(rows[m])
    summary = {
        "day": day,
        "split": day_split,
        "rows_in": n_in,
        "vessels_in": len(rows),
        "eligible": eligible,
        "chosen_by_class": chosen,
        "rows_kept": len(kept),
    }
    return header, kept, summary


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description="Select one day of AIS reports (spec 049)")
    p.add_argument("--config", required=True)
    p.add_argument("--day", required=True, help="YYYY-MM-DD")
    p.add_argument("--out", required=True, help=".csv.gz of the kept raw rows")
    p.add_argument("--summary", required=True)
    p.add_argument("--source-sha256", default="")
    p.add_argument("--source-url", default="")
    a = p.parse_args(argv)
    cfg = json.loads(Path(a.config).read_text())
    inp: TextIO = io.TextIOWrapper(sys.stdin.buffer, encoding="utf-8", newline="")
    header, kept, summary = select(inp, a.day, cfg)
    with gzip.GzipFile(a.out, "wb", mtime=0) as g:
        g.write(header.encode())
        for line in kept:
            g.write(line.encode())
    summary["config_sha256"] = hashlib.sha256(Path(a.config).read_bytes()).hexdigest()
    summary["source_sha256"] = a.source_sha256
    summary["source_url"] = a.source_url
    summary["out_sha256"] = hashlib.sha256(Path(a.out).read_bytes()).hexdigest()
    Path(a.summary).write_text(json.dumps(summary, indent=1) + "\n")
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
