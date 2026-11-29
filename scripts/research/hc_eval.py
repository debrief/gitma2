"""Spec 041: evaluate the declaration grid from tma2-hcut's paths.

    uv run python scripts/research/hc_eval.py --man <dir> --held <dir> --out <record> [--setting m,q,gate]

Reads the manoeuvring and held-course runs (hcut-<condition>-*.json), applies every setting of
configs/hc/protocol.json to the stored paths (``headroom.hard.declare``), and writes
summary.json and tables.md: for each setting the held-course false-declaration rate by
condition, and hardened ÷ unhardened on manoeuvring engagements in range, course and speed
(geometric mean over engagements of the per-engagement median error over the scored rows).
The protocol's rule picks the setting; ``--setting`` reads a given one instead (the check on a
second seed). Cheaper search variants are compared with the full search at the unhardened and
the chosen declaration.
"""

from __future__ import annotations

import argparse
import glob
import json
import math
from pathlib import Path
from typing import Any

import numpy as np

from tma2.headroom.hard import declare

ROOT = Path(__file__).resolve().parents[2]
BOOT = 2000
EPS = (1e-4, 1e-3, 1e-3)  # floors for range (log), course (rad), speed (m/s) medians


def load(src: str, pack: str | None) -> dict[str, list[dict[str, Any]]]:
    """Engagements by condition. Records written before the tool stored ownship's position at
    the scored rows take it from ``pack``: the same seed and ranges generated without errors
    (ownship's track does not depend on the bearing-error condition)."""
    own: dict[int, Any] = {}
    out: dict[str, list[dict[str, Any]]] = {}
    for path in sorted(glob.glob(f"{src}/hcut-*.json")):
        doc = json.loads(Path(path).read_text())
        for e in doc["engagements"]:
            if "own" not in e:
                if not own:
                    from tma2.segment.score import iter_selected

                    assert pack, "these records need --man-pack / --held-pack"
                    own = {j: o for j, _m, o, _t, _b in iter_selected(pack, 0, 1 << 30)}
                o = own[e["ordinal"]]
                e["own"] = [[float(o[k, 1]), float(o[k, 2])] for k in e["rows"]]
        out.setdefault(doc["header"]["condition"], []).extend(doc["engagements"])
    return out


def errors(e: dict[str, Any], variant: str, setting: tuple[float, float, Any]) -> np.ndarray | None:
    """[rows, 3] absolute errors (log range, course rad, speed m/s) and the declared counts."""
    m, q, g = setting
    out = []
    for row, tr in zip(e["variants"][variant], e["truth"], strict=True):
        if row["path"] is None:
            return None
        h = row["path"][declare(row, m, q, tuple(g) if g else None)]
        x, y, vx, vy = h["state"]
        ox, oy = e["own"][len(out)]
        rng = math.hypot(x - ox, y - oy)
        course = math.atan2(vx, vy)
        dc = abs(math.atan2(math.sin(course - tr[1]), math.cos(course - tr[1])))
        out.append([abs(math.log(rng / tr[0])), dc, abs(math.hypot(vx, vy) - tr[2])])
    return np.asarray(out) if out else None


def declared_any(e: dict[str, Any], variant: str, setting: tuple[float, float, Any]) -> bool:
    m, q, g = setting
    return any(
        row["path"] is not None
        and len(row["path"][declare(row, m, q, tuple(g) if g else None)]["spans"]) > 0
        for row in e["variants"][variant]
    )


def spans_of(e: dict[str, Any], variant: str, setting: tuple[float, float, Any]) -> list[Any]:
    m, q, g = setting
    return [
        None if row["path"] is None
        else row["path"][declare(row, m, q, tuple(g) if g else None)]["spans"]
        for row in e["variants"][variant]
    ]  # fmt: skip


def ratio(
    a: list[np.ndarray], b: list[np.ndarray], rng: np.random.Generator | None
) -> list[dict[str, Any]]:
    """a ÷ b per engagement (median error over rows), per quantity."""
    out = []
    for c in range(3):
        lr = np.array([math.log(max(float(np.median(x[:, c])), EPS[c]) /
                                max(float(np.median(y[:, c])), EPS[c]))
                       for x, y in zip(a, b, strict=True)])  # fmt: skip
        r: dict[str, Any] = {"n": int(lr.size), "ratio": float(np.exp(lr.mean())),
                             "median": float(np.exp(np.median(lr))),
                             "twice_as_bad": float((lr > math.log(2)).mean()),
                             "twice_as_good": float((lr < -math.log(2)).mean())}  # fmt: skip
        if rng is not None:
            bt = lr[rng.integers(0, lr.size, (BOOT, lr.size))].mean(1)
            r["ci"] = [float(np.exp(np.quantile(bt, 0.025))), float(np.exp(np.quantile(bt, 0.975)))]
        out.append(r)
    return out


def rate(flags: np.ndarray, rng: np.random.Generator | None) -> dict[str, Any]:
    r: dict[str, Any] = {"n": int(flags.size), "rate": float(flags.mean())}
    if rng is not None:
        bt = flags[rng.integers(0, flags.size, (BOOT, flags.size))].mean(1)
        r["ci"] = [float(np.quantile(bt, 0.025)), float(np.quantile(bt, 0.975))]
    return r


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--man", required=True)
    ap.add_argument("--held", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--man-pack")
    ap.add_argument("--held-pack")
    ap.add_argument("--setting", help="margin,quiet,gate as JSON list, e.g. '[5,0.1,null]'")
    a = ap.parse_args()
    proto = json.loads((ROOT / "configs/hc/protocol.json").read_text())
    base = (
        proto["unhardened"]["margin"],
        proto["unhardened"]["quiet"],
        proto["unhardened"]["gate"],
    )
    grid = [(m, q, g) for m in proto["margins"] for q in proto["quiets"] for g in proto["gates"]]
    man, held = load(a.man, a.man_pack), load(a.held, a.held_pack)
    held = {c: [e for e in es if not e["manoeuvres"]] for c, es in held.items()}
    rng = np.random.default_rng(41)

    def evaluate(s: tuple[float, float, Any], boot: bool) -> dict[str, Any]:
        r = rng if boot else None
        res: dict[str, Any] = {"setting": list(s), "held": {}, "man": {}}
        for c, es in held.items():
            res["held"][c] = rate(np.array([declared_any(e, "full", s) for e in es], float), r)
        for c, es in man.items():
            pairs = [(errors(e, "full", s), errors(e, "full", base)) for e in es]
            ok = [(x, y) for x, y in pairs if x is not None and y is not None]
            res["man"][c] = ratio([x for x, _ in ok], [y for _, y in ok], r)
        return res

    table = [evaluate(s, False) for s in grid]
    line = float(proto["accuracy_line"])
    ok = [t for t in table
          if all(t["man"][c][0]["ratio"] <= line for c in ("off", "all-central") if c in t["man"])]  # fmt: skip
    key = lambda t: (t["held"]["all-central"]["rate"], t["setting"][0], t["setting"][1],  # noqa: E731
                     t["setting"][2] is not None)  # fmt: skip
    chosen = min(ok, key=key)["setting"] if ok else list(base)
    if a.setting:
        chosen = json.loads(a.setting)
    cs = (chosen[0], chosen[1], chosen[2])
    summary: dict[str, Any] = {
        "protocol": proto,
        "grid": table,
        "within_line": len(ok),
        "chosen": chosen,
        "unhardened": evaluate(base, True),
        "hardened": evaluate(cs, True),
        "alone": {
            "margin": [evaluate((m, base[1], None), False) for m in proto["margins"]],
            "quiet": [evaluate((base[0], q, None), False) for q in proto["quiets"]],
            "gate": [evaluate((base[0], base[1], g), False) for g in proto["gates"]],
        },
        "variants": {},
    }
    for c, es in man.items():
        for v in es[0]["variants"]:
            if v == "full":
                continue
            for label, s in (("unhardened", base), ("hardened", cs)):
                pairs = [(errors(e, v, s), errors(e, "full", s)) for e in es]
                okp = [(x, y) for x, y in pairs if x is not None and y is not None]
                same = [x == y for e in es
                        for x, y in zip(spans_of(e, v, s), spans_of(e, "full", s), strict=True)]  # fmt: skip
                sec = [row["seconds"] for e in es for row in e["variants"][v]]
                sec0 = [row["seconds"] for e in es for row in e["variants"]["full"]]
                summary["variants"].setdefault(c, {}).setdefault(v, {})[label] = {
                    "ratio": ratio([x for x, _ in okp], [y for _, y in okp], rng),
                    "same_history": float(np.mean(same)),
                    "seconds": float(np.mean(sec)), "seconds_full": float(np.mean(sec0)),
                }  # fmt: skip
    conds_h = sorted(held)
    lines = ["# Spec 041: the declaration grid", "",
             f"Manoeuvring engagements: { {c: len(es) for c, es in man.items()} }; held course: "
             f"{ {c: len(es) for c, es in held.items()} }. {len(ok)} of {len(grid)} settings within "
             f"the {line} line. Chosen: margin {chosen[0]}, quiet {chosen[1]}, gate {chosen[2]}.", ""]  # fmt: skip

    def row(t: dict[str, Any]) -> str:
        h = " | ".join(f"{t['held'][c]['rate']:.3f}" for c in conds_h)
        mm = " | ".join(f"{t['man'][c][0]['ratio']:.3f}" for c in sorted(t["man"]))
        return f"| {t['setting'][0]} | {t['setting'][1]} | {t['setting'][2]} | {h} | {mm} |"

    head = ("| margin | quiet | gate | " + " | ".join(f"false, {c}" for c in conds_h) + " | "
            + " | ".join(f"range ÷ unhardened, {c}" for c in sorted(man)) + " |")  # fmt: skip
    sep = "|" + "---|" * (3 + len(conds_h) + len(man))
    for title, rows in (("Each measure alone", summary["alone"]["margin"] + summary["alone"]["quiet"]
                         + summary["alone"]["gate"]),
                        ("Settings within the line, lowest primary false rate first",
                         sorted(ok, key=key)[:25])):  # fmt: skip
        lines += [f"## {title}", "", head, sep, *[row(t) for t in rows], ""]
    lines += ["## Unhardened and chosen, with intervals", ""]
    for label in ("unhardened", "hardened"):
        t = summary[label]
        lines.append(f"- **{label}** {t['setting']}: false declarations " + "; ".join(
            f"{c} {t['held'][c]['rate']:.3f} [{t['held'][c]['ci'][0]:.3f}, {t['held'][c]['ci'][1]:.3f}]"
            for c in conds_h) + ". Range, course, speed ÷ unhardened: " + "; ".join(
            f"{c} " + ", ".join(f"{q['ratio']:.3f} [{q['ci'][0]:.3f}, {q['ci'][1]:.3f}] (median "
                                f"{q['median']:.2f}, twice as bad {q['twice_as_bad']:.2f})"
                                for q in t["man"][c]) for c in sorted(t["man"])) + ".")  # fmt: skip
    lines += ["", "## Cheaper searches against the full search", "",
              "| condition | variant | declaration | range ratio | same history | s per estimate | full |",
              "|---|---|---|---|---|---|---|"]  # fmt: skip
    for c, vs in summary["variants"].items():
        for v, by in vs.items():
            for label, r in by.items():
                q = r["ratio"][0]
                lines.append(f"| {c} | {v} | {label} | {q['ratio']:.3f} [{q['ci'][0]:.3f}, "
                             f"{q['ci'][1]:.3f}] | {r['same_history']:.3f} | {r['seconds']:.1f} | "
                             f"{r['seconds_full']:.1f} |")  # fmt: skip
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    (out / "tables.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
