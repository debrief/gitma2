# AIS-fitted switching smoother (`ais-smooth`): development record

Development only. Nothing registered, no seed claimed, no test day opened, no money spent.

## What it is

`src/tma2/timelate/aissmooth.py`: after `ctl` declares its track, an iterated extended RTS
smoother re-fits the whole period under a motion prior fitted to real ships. Process noise
switches per 60-s window between a quiet and a manoeuvring white-acceleration intensity
(two-component mixture of 2-D velocity changes, EM over window responsibilities). It runs on
`ctl`'s own edited bearings and effective sd, starting from `ctl`'s track.

Entry point: `aissmooth.system(pb, priors, c_states, spc, settings,
Params.load("configs/timelate/aissmooth.json"))` returns (control track, ctl track, note).

## Fit (training days only)

`scripts/research/aissmooth_bank.py` and `aissmooth_fit.py` on 16 of the sprint pool's 51
training days (every 6th vessel; `configs/real/selection-sprint.json`). Result in
`configs/timelate/aissmooth.json`: q_quiet 1.412e-5, q_man 2.309e-3 m^2/s^3, p_man 0.2546.

## Tuning (validation days only, spent seed 382)

`scripts/research/aissmooth_val.py`: `tengage` engagements around 63 validation-day tracks
(61 scored), `ctl` from nothing, smoother at q_scale 0.25 / 1 / 4. Reader
`scripts/research/aissmooth_read.py`, output `read.txt`. Choice: q_scale
with the best all-engagement range geometric mean.

ctl ÷ smoother at the chosen q_scale 1 (fitted values unscaled):

| | geomean [95%] | median | twice as good | twice as bad |
|---|---|---|---|---|
| range, all 61 | 1.162 [0.946, 1.433] | 1.069 | 0.20 | 0.08 |
| range, quiet 32 | 1.278 [0.946, 1.736] | 1.074 | 0.25 | 0.09 |
| range, manoeuvring 29 | 1.047 [0.793, 1.323] | 1.012 | 0.14 | 0.07 |
| course, all | 1.104 [0.979, 1.247] | 1.121 | 0.11 | 0.07 |
| speed, all | 1.059 [0.915, 1.225] | 1.024 | 0.15 | 0.10 |

## Critical reading

- Not separated on any quantity: every interval contains 1. 61 engagements see about 1.3.
- q_scale was chosen on the same 61 engagements it is read on; the 1.16 is optimistic.
  q_scale 4 already loses on manoeuvring tracks (0.84), so the fitted value is near an edge.
- Gain sits on quiet tracks, consistent with the earlier finding that `ctl` over-declares there.
- The smoother cannot change `ctl`'s declared history; it only reshapes the track.
- Twin (Annex B) cost not measured here; see the addendum.

## Addendum (2026-12-17): what spec 054's sealed test measured

Spec 054 scored `ais-smooth` beside its learned models on the sealed test days (seed 401;
`experiments/20261210-ais054-test/tables.md`), started from `ctl`'s stored declared track
(every sixth row, interpolated; the start agrees with the record to 4e-4). `ctl` ÷ ais-smooth:

| split | range | course | speed |
|---|---|---|---|
| real AIS, 180 | 1.31 [1.18, 1.45] (median 1.21) | 1.23 [1.16, 1.31] | 1.35 [1.22, 1.49] |
| wander twins | 0.95 [0.84, 1.08] (median 1.03) | 1.04 [0.94, 1.16] | 0.97 [0.86, 1.10] |
| Annex B, 182 | **0.28 [0.21, 0.36]** (median 0.39) | 0.36 [0.29, 0.45] | 0.25 [0.19, 0.32] |

The gain on real tracks is larger than either earlier read (1.16 here, 1.08 on spec 054's
validation read). On Annex B targets the smoother is about 3.5 times worse than `ctl` in range,
because a prior fitted to real ships smooths through Annex B's sharp manoeuvres. It is a control
for real-like targets only, not a system. The learned AIS models beat it on real tracks by 1.16
to 1.21 [1.04, 1.34] and cost far less on Annex B (0.85 to 0.87).
