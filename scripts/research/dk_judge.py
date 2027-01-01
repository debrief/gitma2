"""Danish tracks check (2027-01-01): the AIS model on Danish and US real tracks, one run.

    python scripts/research/dk_judge.py <resolved plan.json> <dir of rows and info> <out dir>

Rows are ``fan_bands.mjs`` parts (``<split>.rows.json``: the search and the model scored on the
same display rows of the same engagements) and ``dk_cases.py info`` files (``<split>.info.json``).
Writes ``summary.json`` and ``tables.md``; the rule is the plan's ``rule`` block, written before
any Danish day was fetched. Bootstrap over engagements, each pool on its own.
"""
# ruff: noqa: E501

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import numpy as np

BOOT = 4000
KEYS = ("range", "range50", "err", "width", "course", "speed")


def load(d: Path, split: str) -> tuple[list[str], dict[str, np.ndarray], dict[str, Any]]:
    rows = {r["id"]: r for r in json.loads((d / f"{split}.rows.json").read_text())}
    info = json.loads((d / f"{split}.info.json").read_text())
    ids = sorted(i for i in rows if "AIS model" in rows[i]["res"] and "search" in rows[i]["res"])
    a = {
        "model": np.array([[rows[i]["res"]["AIS model"][k] for k in KEYS] for i in ids], float),
        "search": np.array([[rows[i]["res"]["search"][k] for k in KEYS] for i in ids], float),
    }
    drift = "search + drift x3"
    if ids and all(drift in rows[i]["res"] for i in ids):
        a["drift"] = np.array([[rows[i]["res"][drift][k] for k in KEYS] for i in ids], float)
    return ids, a, info


def gm(x: np.ndarray) -> float:
    return float(np.exp(np.mean(np.log(x))))


def interval(v: list[float]) -> list[float]:
    return [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))]


def read(
    a: dict[str, np.ndarray], rng: np.random.Generator
) -> tuple[dict[str, Any], dict[str, np.ndarray]]:
    m, s = a["model"], a["search"]
    n = len(m)
    ratio = s[:, 2] / m[:, 2]
    ix = rng.integers(0, n, (BOOT, n))
    draws = {
        "band": m[ix, 0].mean(axis=1),
        "lead": np.exp(np.log(ratio)[ix].mean(axis=1)),
        "err": np.median(m[ix, 2], axis=1),
        "search_err": np.median(s[ix, 2], axis=1),
        "search_band": s[ix, 0].mean(axis=1),
    }
    out: dict[str, Any] = {
        "engagements": n,
        "model_band90": [float(m[:, 0].mean()), interval(list(draws["band"]))],
        "model_band50": float(m[:, 1].mean()),
        "model_median_range_error": [float(np.median(m[:, 2])), interval(list(draws["err"]))],
        "search_median_range_error": [
            float(np.median(s[:, 2])),
            interval(list(draws["search_err"])),
        ],
        "search_band90": [float(s[:, 0].mean()), interval(list(draws["search_band"]))],
        "search_over_model_gm": [gm(ratio), interval(list(draws["lead"]))],
        "search_over_model_median": float(np.median(ratio)),
        "model_better": float(np.mean(ratio > 1)),
        "model_twice_as_good": float(np.mean(ratio > 2)),
        "model_twice_as_bad": float(np.mean(ratio < 0.5)),
        "model_band_half_width": float(np.median(m[:, 3])),
        "search_band_half_width": float(np.median(s[:, 3])),
        "model_course_band90": float(m[:, 4].mean()),
        "model_speed_band90": float(m[:, 5].mean()),
    }
    if "drift" in a:
        out["drift_band90"] = float(a["drift"][:, 0].mean())
    return out, draws


def pool(info: dict[str, Any], ids: list[str]) -> dict[str, Any]:
    v = [info[i] for i in ids]
    cls: dict[str, int] = {}
    for x in v:
        cls[x["class"]] = cls.get(x["class"], 0) + 1
    q = lambda k: [float(np.percentile([x[k] for x in v], p)) for p in (25, 50, 75)]  # noqa: E731
    return {
        "classes": dict(sorted(cls.items())),
        "share_with_a_derived_manoeuvre": float(np.mean([x["derived_manoeuvres"] > 0 for x in v])),
        "derived_manoeuvres_mean": float(np.mean([x["derived_manoeuvres"] for x in v])),
        "speed_mps_quartiles": q("speed_mps"),
        "course_moved_deg_quartiles": q("course_moved_deg"),
        "course_net_deg_quartiles": q("course_net_deg"),
        "range_mean_m_quartiles": q("range_mean_m"),
    }


def by(a: dict[str, np.ndarray], info: dict[str, Any], ids: list[str], key: Any) -> dict[str, Any]:
    out = {}
    names = sorted({key(info[i]) for i in ids})
    for nm in names:
        k = np.array([key(info[i]) == nm for i in ids])
        if k.sum() < 8:
            continue
        m, s = a["model"][k], a["search"][k]
        out[nm] = {
            "engagements": int(k.sum()),
            "model_band90": float(m[:, 0].mean()),
            "model_median_range_error": float(np.median(m[:, 2])),
            "search_median_range_error": float(np.median(s[:, 2])),
            "search_over_model_gm": gm(s[:, 2] / m[:, 2]),
        }
    return out


def main(plan_file: str, rows: str, out: str) -> None:
    plan = json.loads(Path(plan_file).read_text())
    rule = plan["rule"]
    d, o = Path(rows), Path(out)
    o.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(0)
    res: dict[str, Any] = {"splits": {}, "pools": {}, "by_class": {}, "by_turning": {}}
    draws = {}
    for split in plan["splits"]:
        ids, a, info = load(d, split)
        res["splits"][split], draws[split] = read(a, rng)
        res["pools"][split] = pool(info, ids)
        res["by_class"][split] = by(a, info, ids, lambda x: x["class"])
        res["by_turning"][split] = by(
            a, info, ids, lambda x: "a derived manoeuvre" if x["derived_manoeuvres"] else "none"
        )
    verdicts = {}
    worse = holds = True
    fired = []
    for cond, (us, dk) in rule["conditions"].items():
        band, lo_hi = res["splits"][dk]["model_band90"]
        rel = draws[dk]["lead"] / draws[us]["lead"]
        point = (
            res["splits"][dk]["search_over_model_gm"][0]
            / res["splits"][us]["search_over_model_gm"][0]
        )
        ri = interval(list(rel))
        err = draws[dk]["err"] / draws[us]["err"]
        w1 = lo_hi[1] < rule["band_line"]
        w2 = ri[1] < 1.0 and point < rule["lead_worse_below"]
        h = band >= rule["band_line"] and point >= rule["lead_holds_at_least"]
        verdicts[cond] = {
            "danish_band90": [band, lo_hi],
            "us_band90": res["splits"][us]["model_band90"],
            "band_difference_danish_minus_us": [
                band - res["splits"][us]["model_band90"][0],
                interval(list(draws[dk]["band"] - draws[us]["band"])),
            ],
            "lead_danish_over_us": [point, ri],
            "model_median_error_danish_over_us": [
                res["splits"][dk]["model_median_range_error"][0]
                / res["splits"][us]["model_median_range_error"][0],
                interval(list(err)),
            ],
            "search_median_error_danish_over_us": [
                res["splits"][dk]["search_median_range_error"][0]
                / res["splits"][us]["search_median_range_error"][0],
                interval(list(draws[dk]["search_err"] / draws[us]["search_err"])),
            ],
            "W1_band_wholly_below_line": bool(w1),
            "W2_lead_lost": bool(w2),
            "holds": bool(h),
        }
        if w1:
            fired.append(f"W1 ({cond})")
        if w2:
            fired.append(f"W2 ({cond})")
        holds = holds and h
    worse = bool(fired)
    res["rule"] = verdicts
    res["outcome"] = "clearly worse" if worse else ("holds up" if holds else "not separated")
    res["fired"] = fired
    (o / "summary.json").write_text(json.dumps(res, indent=1) + "\n")

    pc = lambda x: f"{100 * x:.1f}%"  # noqa: E731
    f3 = lambda x: f"{x:.3f}"  # noqa: E731
    iv = lambda p, fmt=f3: f"{fmt(p[0])} [{fmt(p[1][0])}, {fmt(p[1][1])}]"  # noqa: E731
    L = ["# The AIS model on Danish and US real tracks", ""]
    L += [
        f"Outcome by the rule written beforehand: **{res['outcome']}**"
        + (f" ({', '.join(fired)})" if fired else "")
        + ".",
        "",
    ]
    L += [
        "## By split",
        "",
        "| | " + " | ".join(plan["splits"][s]["title"] for s in plan["splits"]) + " |",
        "|---|" + "---|" * len(plan["splits"]),
    ]
    S = res["splits"]
    line = lambda name, fn: L.append(f"| {name} | " + " | ".join(fn(S[s]) for s in S) + " |")  # noqa: E731
    line("engagements", lambda x: str(x["engagements"]))
    line("model: 90% range band held the truth", lambda x: iv(x["model_band90"]))
    line("model: 50% range band", lambda x: f3(x["model_band50"]))
    line("model: median range error", lambda x: iv(x["model_median_range_error"], pc))
    line("search: median range error", lambda x: iv(x["search_median_range_error"], pc))
    line("search ÷ model, geometric mean", lambda x: iv(x["search_over_model_gm"]))
    line("search ÷ model, median engagement", lambda x: f3(x["search_over_model_median"]))
    line(
        "model better / twice as good / twice as bad",
        lambda x: (
            f"{x['model_better']:.2f} / {x['model_twice_as_good']:.2f} / {x['model_twice_as_bad']:.2f}"
        ),
    )
    line("search's own 90% band", lambda x: iv(x["search_band90"]))
    line("search + drift × 3 band", lambda x: f3(x["drift_band90"]) if "drift_band90" in x else "")
    line(
        "band half-width × ÷: model / search",
        lambda x: f"{x['model_band_half_width']:.3f} / {x['search_band_half_width']:.3f}",
    )
    line(
        "model: 90% course band, speed band",
        lambda x: f"{x['model_course_band90']:.2f}, {x['model_speed_band90']:.2f}",
    )
    L += [
        "",
        "## The rule's readings",
        "",
        "| condition | Danish band | US band | Danish − US | lead, Danish ÷ US | model error, Danish ÷ US | search error, Danish ÷ US | W1 | W2 | holds |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for c, v in verdicts.items():
        L.append(
            f"| {c} | {iv(v['danish_band90'])} | {iv(v['us_band90'])} | {iv(v['band_difference_danish_minus_us'])} | {iv(v['lead_danish_over_us'])} | {iv(v['model_median_error_danish_over_us'])} | {iv(v['search_median_error_danish_over_us'])} | {v['W1_band_wholly_below_line']} | {v['W2_lead_lost']} | {v['holds']} |"
        )
    L += ["", "## The pools", "", "| | " + " | ".join(S) + " |", "|---|" + "---|" * len(S)]
    P = res["pools"]
    pl = lambda name, fn: L.append(f"| {name} | " + " | ".join(fn(P[s]) for s in P) + " |")  # noqa: E731
    pl("classes", lambda x: ", ".join(f"{k} {v}" for k, v in x["classes"].items()))
    pl("share with a derived manoeuvre", lambda x: f"{x['share_with_a_derived_manoeuvre']:.2f}")
    pl("derived manoeuvres, mean", lambda x: f"{x['derived_manoeuvres_mean']:.2f}")
    pl("speed, m/s (quartiles)", lambda x: " / ".join(f"{v:.1f}" for v in x["speed_mps_quartiles"]))
    pl(
        "course moved in all, degrees (quartiles)",
        lambda x: " / ".join(f"{v:.0f}" for v in x["course_moved_deg_quartiles"]),
    )
    pl(
        "net course change, degrees (quartiles)",
        lambda x: " / ".join(f"{v:.0f}" for v in x["course_net_deg_quartiles"]),
    )
    pl(
        "mean range, km (quartiles)",
        lambda x: " / ".join(f"{v / 1e3:.1f}" for v in x["range_mean_m_quartiles"]),
    )
    for title, key in (
        ("By vessel class", "by_class"),
        ("By whether the period holds a derived manoeuvre", "by_turning"),
    ):
        L += [
            "",
            f"## {title}",
            "",
            "| split | group | engagements | model band | model error | search error | search ÷ model |",
            "|---|---|---|---|---|---|---|",
        ]
        for s, g in res[key].items():
            for nm, v in g.items():
                L.append(
                    f"| {s} | {nm} | {v['engagements']} | {v['model_band90']:.3f} | {pc(v['model_median_range_error'])} | {pc(v['search_median_range_error'])} | {v['search_over_model_gm']:.3f} |"
                )
    (o / "tables.md").write_text("\n".join(L) + "\n")
    print(res["outcome"], fired)


if __name__ == "__main__":
    main(*sys.argv[1:])
