# Implementation Plan: the time-late control on real target tracks (spec 049)

**Branch**: `claude/project-thread-gr2gjz` | **Date**: 2026-12-03 | **Spec**: `spec.md`

## Summary

Real target kinematics from NOAA's public-domain AIS reports, put under the project's simulated
ownship and bearings, each with an Annex B twin, then scored with the time-late tools that
already exist. CPU and CI only; nothing trained. The work is mostly a data path; the scoring
reuses `tma2-tlsolve`/`tma2-tlscore` with the standing `run4` systems.

## What is already known (from the probe, PR 72, run 47177174530)

- CI runners reach the hosts; the session container does not (all fetching runs on CI).
- 2025 daily files: `https://noaaocm.blob.core.windows.net/ais/csv2/csv2025/ais-2025-MM-DD.csv.zst`,
  about 200 MB compressed and 7.3 M rows a day; columns `mmsi, base_date_time, longitude,
  latitude, sog, cog, heading, vessel_name, imo, call_sign, vessel_type, status, length, width,
  draft, cargo, transceiver`. Reports keep their own seconds, about one a minute per vessel.

## Design

### 1. Selection and the committed raw subset (`.github/workflows/ais-fetch.yml`, `src/tma2/real/ais.py`)

- A selection file `configs/real/selection.json` names the source days (fixed before any track
  is looked at: one day per fortnight of 2025, from a seeded draw) and the rules.
- On CI, per day: stream-decompress, keep vessels underway (sog ≥ 3 kn for most of a 2-hour
  span), type classes cargo (70–79), tanker (80–89), passenger (60–69), fishing (30), other
  vessels with a length; draw at most N vessels per class per day by a hash of (mmsi, day) so the
  choice is reproducible and blind to the tracks' shapes.
- Commit, per day, `real/ais/2025-MM-DD.csv.gz`: the raw rows of the drawn vessels, unaltered,
  plus `real/ais/manifest.json` (source URL, SHA-256 of the source file, rule digest, rows
  kept). Expected size: a few MB a day; target 20–30 MB in all.
- Splits by a fixed hash: of the day (development / validation / test, 1:1:2) and of the MMSI
  (a vessel stays in one split; rows of a vessel whose hash disagrees with its day's split are
  dropped).

### 2. Periods (`src/tma2/real/track.py`)

- Per vessel: local equirectangular frame at the track's first fix (metres; error under 0.1%
  over 50 km), time from 0.
- Clean: drop duplicate times, fixes implying > 40 kn, isolated jumps; split at gaps > 3 min.
- Interpolate to 5-s rows by a smoothing spline in x and y (smoothing set so the residual sd is
  about 10 m), course and speed from its derivative.
- Cut 2-hour periods (non-overlapping, start at the first eligible row) with speed ≥ 3 kn
  throughout; keep counts by reason and class.
- FR-003 check: Annex B targets from the long simulator, sampled at one fix a minute with ±1 s
  jitter and 10 m noise, rebuilt the same way; compare the derived table (below) with their
  true manoeuvres (found, missed, timing) and the rebuilt track with the truth.

### 3. Derived manoeuvre table (`src/tma2/real/segment.py`)

- Course rate and acceleration from the spline; a manoeuvre is a maximal run where |course
  rate| > r₀ or |acceleration| > a₀ for at least 30 s, merged across gaps < 60 s; kind
  `course`, `speed` or `both`. r₀, a₀ chosen on development so that the FR-003 check finds
  Annex B manoeuvres best; then frozen.
- Output in `Period.meta["manoeuvres"]` form (`start_index`, `end_index`, `kind`), so
  `spans()`, matching and the reference read it unchanged.

### 4. Ownship, bearings and twins (`src/tma2/real/engage.py`)

- Ownship from `long.sim._ownship` on the real target's positions (legs 20–40 min, turns,
  steered on the true target, held at 3–25 km); start at a range drawn log-uniform 5–20 km and
  a random bearing; bearings at 5 s, σ = 1°, dropouts as Annex B. All from a claimed fresh seed
  (`tma2-seeds claim --spec 049 --simulator real`).
- Twin: an Annex B target (`long.sim._target_plan`/`_target`) from the same initial position,
  course and speed, with its own ownship from the same ownship stream (so ownship speed, leg
  lengths and turn rate match; headings follow its own target), and the same bearing-noise
  stream.
- Mismatch overlays (spec 016's `all-central`) as further splits, applied to these bearings.

### 5. Scoring (existing tools)

- `tma2-tlsolve` gains a split key `real` (like `long`): it builds `Period`s from the committed
  subset and the split's config instead of a pack. Runner `run4` unchanged (`ctl`, C″ as a track,
  one leg, IMM/EKF tracks, references on the derived table); one more system, the search under a
  re-fitted prior (parameters fitted on development tracks by
  `scripts/research/real_prior_fit.py`).
- `src/tma2/real/study.py`: R1 to R4 (paired per period, bootstrap over source days, thirds of
  the bound, median ratio and shares twice as good or bad, period counts).
- Workflow `realtl/**` → `.github/workflows/realtl.yml` (shards of `tma2-tlsolve`, then the
  study), results branches `results/realtl-<run id>`.

### 6. Registration

Development (development days), then a decision record with plan digest, code digest, the frozen
r₀/a₀, the re-fitted prior's digest, the soundness band and the decision rule; `tma2-reglint`;
validation then test, each scored once.

## Constitution check

- Mock data except the 1.4.0 AIS exception: public-domain raw reports, committed with digests;
  no vessel named in records, figures or posts (figures show local frames only).
- Seeded randomness only; fresh seeds claimed before generation; the reported estimate comes
  from the declared (arc) layer; one leg, the IMM/EKF and a reference on the same rows;
  efficiency by thirds of the bound.

## Risks and stops

- If the FR-003 check misses more than a quarter of Annex B manoeuvres over 15° that a 5-s
  build finds, stop and switch to a raw-rate source before registration.
- If fewer than 1,000 eligible periods per split survive, add days (the selection's draw
  extends; the rule is fixed).
- Container restarts: every step over a few minutes runs on CI.

## Changes during the build

- 2026-12-03: the first fetch (run 47183927759; 26 days, 8 vessels a class, 9.2 MB, 691,240
  rows) gave 263 / 366 / 810 two-hour underway periods (gaps ≤ 3 min, speed ≥ 3 kn) against
  SC-001's 1,000 a split, counted without looking at any track's shape. The selection now draws
  two days a fortnight (the first draw unchanged) and 16 vessels a class. Reports are sparser
  than one a minute: gap median 71 s, 90th percentile 180 s, 99th 486 s; the gap rule is set
  in T006 on development. Bootstrap units: source days (12 / 11 / 29).
- 2026-12-03: second fetch (run 47184928120): 52 days, 4,160 vessels, 2,752,024 raw rows, 36 MB
  under `real/ais/`; 1,092 / 1,247 / 3,641 two-hour underway periods by the same count.
- 2026-12-04: the development run (`experiments/20261204-real-dev-run/`) showed the engagements
  carried their manoeuvre table outside `parameters`, so the bound ignored manoeuvres; fixed in
  `real/engage.py`. On real periods the reference told the derived history is worse than `ctl`
  (0.67), so it cannot serve as a reference on real data: the registered study reads R1, R2 and
  R4 against the twins and C″, and reports the reference only beside.
