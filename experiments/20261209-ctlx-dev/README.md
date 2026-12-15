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

Paired on CI over 38 periods (runs 48198935763 / 48200098389): noise-free ÷ noisy 0.67
[0.50, 0.88], median 0.74. The same input on two CPU families can move `ctl` a lot (ordinal 3:
0.078 against 0.297), so part of the noise-free residual is `ctl`'s search landing elsewhere,
not the motion model alone: read it as "model mismatch plus search and declaration". With perfect bearings `ctl` keeps most of its real-track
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
tracks and no gain even with perfect bearings: the mechanism test fails for this setting.** With
the mean the twin cost is a point estimate only (range 0.94 [0.78, 1.16], course 0.79
[0.60, 1.03]). "Fails" covers this one setting: course wander only, coefficient sd 0.1 rad
(about 6°), where spec 052 measured real drift at a median 10° and 52° at the 90th percentile.
By the protocol's line (interval wholly above 1 on real) ctl-x is not worth registering.

## 3. What the checks behind it do and do not show (corrected after review)

- `scripts/research/ctlx_identify.py` (`local/identify.txt`): a free spline track fitted to
  noise-free real bearings from the truth's projection drifts in range at χ² ≈ 0. **This is a
  tautology, withdrawn as evidence**: with bearings only and a free track, ownship + r(t)·u(t)
  fits any bearings for any r(t), real or simulated, and the size of the drift is the optimiser's
  path (300-s knots: starts end 0.3–12% apart). What it restates: range comes from the motion
  model's assumption, so the question is which prior on real ship motion, not more flexibility.
- `scripts/research/ctlx_bayes.py` (`local/bayes-*.ndjson`, 38 real periods, iterated RTS from
  the truth; the initial prior is re-centred each pass, so the truth does not leak): against
  `ctl` on CI, at q = 1e-6 m²/s³ (velocity spread about 0.08 m/s over 2 h: in effect one
  constant-velocity leg) `ctl` ÷ MAP is 1.28 on the 21 periods with no derived manoeuvre (MAP
  better in 13) and 0.45 on the 17 with one (better in 5); at q = 1e-5 1.29 and 0.51; at 1e-4
  0.99 and 0.61; twins 0.23–0.26 error. q was chosen in hindsight. **What it supports: `ctl`
  over-declares on quiet real tracks** (43 manoeuvres on the 21 quiet periods; 116 against 41
  derived overall), not a smooth-wander prior.

## 4. Beside: the hedged track on spec 049's test record (stored, 395 periods)

Against the standing declared system `ctl-d1-q0.01` (the first draft compared with the
undeclared `err_ctl`; corrected): `ctl-d1-q0.01` ÷ `ctl-h1` range 1.06 [1.02, 1.10] (median
1.02), course 1.03 [1.00, 1.05], speed 1.01 [0.97, 1.05]; period bootstrap (spec 049 clustered
by day, so these intervals are too narrow). Small and suggestive; the test record has been read
before.

## 5. Re-declaration on ctl's stored paths: is the over-declaration a marginal call?

`scripts/research/redeclare.py` refits every step of `ctl`'s stored elimination path (spec 049
runs) and reads the declaration at other margins and quiet probabilities from the stored
evidences (`redeclare_read.py`; 81–88% of steps and 97–98% of declared steps reproduce within 2
nats; local CPU, partial: 48 validation and 60 test real periods when read).

`ctl` (margin 1, quiet 0.01) ÷ re-declared, range, geometric mean [period bootstrap], median:

| margin | real val (48): declared | range | real test (60): declared | range | test speed |
|---|---|---|---|---|---|
| 1 (standing) | 134 | 1 | 208 | 1 | 1 |
| 3 | 124 | 1.04 [0.97, 1.13], 1.00 | 199 | 0.99 [0.96, 1.03], 1.00 | 1.05 |
| 5 | 115 | 1.07 [0.94, 1.20], 1.00 | 184 | 1.05 [0.98, 1.14], 1.00 | 1.10 [1.02, 1.21] |
| 8 | 103 | 1.11 [0.98, 1.25], 1.00 | 172 | 1.11 [0.99, 1.26], 1.00 | 1.19 [1.07, 1.36] |

The quiet probability changes nothing (the paths' last steps are thousands of nats down). Even a
margin of 8 removes only a fifth of the declarations: on real tracks the evidence for the
"extra" manoeuvres is large, because the drift genuinely costs the arc model's fit. Removing
them helps a little on average (range about 1.1, speed 1.1–1.2, median 1.00, intervals mostly
spanning 1). **The over-declaration is not a threshold problem.**

## Verdict

- The leg-and-turn model's mismatch with real ships is a real part of `ctl`'s real-track error
  (noise-free 0.67 of noisy).
- Neither more flexibility (ctl-x) nor a stricter declaration (margins up to 8) recovers it:
  no setting tried has an interval wholly above 1 on real tracks.
- What is left is the prior: how real ships actually move. A nearly-straight smoother wins on
  quiet real periods and loses badly on manoeuvring ones, so the prior has to be mixed
  (nearly-constant velocity with rare manoeuvres) and fitted to real tracks, not hand-written.
- That is exactly what a learned whole-period model trained on AIS targets is placed to learn,
  and exactly what a classical control must also be given before any learned gain is credited
  (spec 037's lesson): a switching-q smoother whose q values and switch rate are fitted on
  development AIS tracks, started from C″ or `ctl`, scored beside the learned model on the same
  fresh AIS days, split quiet / manoeuvring.
