# A motion model for real ships: ctl-x and what limits ctl on real tracks (development)

Overnight 2026-12-08/09, the owner's choice "a new motion model for real ships" (continuous
wander plus rare turns inside `ctl`'s search). Development only: spent data (spec 049's
validation days, seed 382, and their Annex B twins; spec 049's test record, seed 383, for
stored readings), nothing registered, no fresh seed, nothing trained, no Modal spend. Protocol
`protocol.md` was written before any ctl-x result.

## 1. Decomposition: how much of ctl's real-track error is its motion model?

`ctl` on the same real periods with the bearing noise switched off (same draws times 0, stated
sd unchanged, the correlation widening fixed to the noisy run's decision;
`scripts/research/ctlx_noisefree_local.py`, `local/noisefree-summary.txt`; 18 periods, local CPU):

| | median range error |
|---|---|
| `ctl`, real, noisy | 0.0208 |
| `ctl`, real, noise-free | 0.0139 (paired noise-free ÷ noisy 0.59 [0.37, 0.85], median 0.74) |
| `ctl`, Annex B twin, noisy | 0.0092 |

On CI over 38 periods (`read-realnf.txt`) noise-free `ctl` reads 0.0211 against 0.0265 noisy
(`read-real.txt`, another job and set). With perfect bearings `ctl` keeps most of its real-track
error, more than the twins' noisy error. With its own widening, noise-free real bearings read a
correlated share of 0.9 (the model's misfit looks like correlated error) and the error grows.

## 2. ctl-x: explicit smooth course wander inside ctl's search

`src/tma2/timelate/cwander.py`. Course wander as cubic B-splines (coefficient sd 0.1 rad,
knots every 3600 s or one cubic over 7200 s), integrated out exactly in the linearisation at
each history's own track (spec 052's `ctl-w` used one fixed reference track), the wander's
volume in each history's evidence, the wander's posterior mean in the reported track. The
design review (subagent) found by a synthetic Schur-complement check that 20-minute knots
inflate the range sd 2–3× (the wander bends at each ownship turn); knots were moved to 1 and 2
hours before any result.

CI runs (`.github/workflows/tl12-evidence.yml`, `scripts/research/ctlx_dev.py`, reader
`ctlx_read.py`): real 48198935763, twin 48198990649, noise-free 48200098389.

`ctl` ÷ system, paired per period, geometric mean [period bootstrap], median:

| | real (38) range | real course | twin (18) range | twin course | noise-free real (38) range |
|---|---|---|---|---|---|
| ctl-x 3600 + mean | 0.93 [0.65, 1.29], 0.98 | 0.93, 1.03 | 0.94 [0.78, 1.16], 0.97 | 0.79 | 1.06 [0.82, 1.36], 1.07 |
| ctl-x 7200 + mean | 0.92 [0.66, 1.26], 1.05 | 0.99, 0.98 | 0.95 [0.79, 1.17], 0.94 | 0.83 | 0.93 [0.70, 1.20], 1.00 |
| ctl-x 3600, no log det, + mean | 0.96 [0.67, 1.33], 1.00 | 0.93 | 0.99 | 0.83 | |
| ctl + the wander mean only | 1.00 | 1.02 | 1.00 | 0.97–0.98 | 1.01 |

Without the posterior mean ctl-x is clearly worse in course (0.64 real). **No gain on real
tracks, a cost on twins, and no gain even with perfect bearings: the mechanism test fails.**
By the protocol's line (interval wholly above 1 on real) ctl-x is not worth registering.

## 3. Why: range on real tracks is not in the bearings once the motion is free

`scripts/research/ctlx_identify.py` (`local/identify.txt`, 9 periods): a free smooth track
(course and log speed as splines), started at the true track's projection and fitted to
**noise-free** real bearings, ends 4–5% off in median range at a χ² of about 0 (knots 5–10 min;
it represents the truth to under 0.04% in range). The bearings are satisfied by a family of
tracks at other ranges; range comes from the constant-velocity assumption between manoeuvres,
and a real ship's wander removes exactly that. A more flexible model therefore cannot win by
itself; only knowledge of how real ships move (a prior) can.

`scripts/research/ctlx_bayes.py` (`local/bayes-*.ndjson`): the MAP track under a
nearly-constant-velocity prior (no legs, white acceleration q), by an iterated RTS smoother
started at the truth (the same answer from starts ±20% in range: unimodal), on noisy bearings.
Median range error on real periods 0.026 (q 1e-6) to 0.039 (q 1e-4) against `ctl`'s 0.021 on
the same 18; on twins 0.23–0.26. Per period it beats `ctl` on most real periods with no derived
manoeuvre (8 of 11) and loses where real manoeuvres are (5 of 7): the smooth prior is right for
quiet real ships, `ctl`'s legs for manoeuvring ones, and neither is right for both.

## 4. Beside: the hedged track on spec 049's test record (stored, 395 periods)

`ctl` ÷ `ctl-h1` (spec 018's hedged track, temperature 1), real: range 1.07 [1.04, 1.10]
(median 1.03), course 1.04 [1.02, 1.06], speed 1.04 [1.01, 1.07]; twins range 1.00, course
1.00, speed 0.94 [0.87, 1.00]. Small, consistent, scored on a test record that has been read
before (reported beside there, never decided).

## 5. Re-declaration on ctl's stored paths

See section added below when `scripts/research/redeclare.py` finishes.
