# Spec 040 (steady-leg headroom): what is fixed before fresh seed 374 is generated

**Draft: not in force until `bound.json` is committed beside it.**

Written 2026-11-28 after development on spent seed 321 (`experiments/20261128-headroom-e{1,2,3}-dev/`)
and before any data of seed 374 exist. Nothing is trained; no detector is built; C is unchanged.
The files in [bound.json](bound.json) are bound by digest and are not edited afterwards.

## Runs (each once)

| Experiment | Data | Run |
|---|---|---|
| E1 omission costs | seed 374, MAN2 ranges, 500 engagements, clean and `all-central` | `sl/e1-test` |
| E2 scan null | seed 374, held-course ranges, 300 engagements, six conditions | `sl/e2-test` |
| E2 systems' false declarations | the first 150 of those, clean and `all-central` | `headroom/sl-e2held-test` |
| E3 altered structure | the same engagements as E1 | `headroom/sl-e3-test`, after E1 (it reads E1's costs) |

E3's costs files (`configs/sl/costs-test-<condition>.json`) are written by
`scripts/research/sl_costs.py` from E1's records and committed before E3 is launched; that is the
only file added between runs.

## Estimands and rules

Intervals are 95% engagement bootstraps. A rule fires only when the interval lies wholly beyond
its line; otherwise the outcome is "undecided" (amendment 1).

**E1 (H1).** A change is read at the last scored row by which it had begun, on the bearings up
to that row. It is *detectable* when its omission cost in the plain solve's σ² units is at least
25 (clean) or 115 (primary: the 5% threshold of E2's development null, whole history, wild
bearings edited). A system *finds* it when a declared transition overlaps
[start − 120 s, end + 120 s] by that row.
- U = share of C″'s misses that are not detectable, clean.
- Rule: U wholly above 2/3: "fewer misses" has no headroom. U wholly below 1/3: H1 rejected,
  missed detectable changes are the first target. Otherwise undecided.
- Beside it, not decided: U under the primary condition; U for C with edited bearings and the
  cut control; U at tolerances 60 and 240 s; U with the whole window's cost; U in whitened
  units; by kind, range and ownship's zig in the following leg; the miss rate by cost band.

**E2 (H2).** The scan maximum on held-course engagements (those with a target change left out).
- Published: 95th and 99th percentiles and the share over 25, by condition, window (whole, 40,
  20, 12 min) and variant (plain, edited, turn rows dropped, both).
- T* = the median omission cost of E1's changes under the primary condition (so half stay
  detectable). Rule: if for no window the edited scan's share over T* under the primary
  condition lies wholly below 0.10, "a stated false-alarm rate under mismatch" is recorded as
  not achievable by a goodness-of-fit test alone; if some window's does, it is achievable at
  T* on that window.
- Caveat fixed now: E1's cost uses every bearing up to the row, so T* matches the whole-history
  window strictly; for shorter windows it is generous to the scan.
- Beside it: each system's false-declaration rate on the same engagements.

**E3 (H3 to H5).** Per engagement, a system's median absolute log range error over the scored
rows, divided by T0's; geometric mean over engagements. Course and speed, the median ratio, the
shares twice as bad and twice as good, and thirds of the range bound are reported beside.
- H3: R± = the larger of T-shift−60 ÷ T0 and T-shift+60 ÷ T0, clean. Rule: wholly above 1.3:
  timing to better than a minute is the main requirement. Wholly below 1.3: it is not.
- H4: T-bounds ÷ T0, clean. Rule: wholly below 0.85: the limits go into every system.
  Both the stiff (tolerance 0.02) and soft (0.2) penalties are scored; the rule reads the
  better of the two, and the record says which.
- H5: T-det ÷ T0, clean. Rule: wholly below 1.1: T-det replaces told-truth as the reference in
  "gap recovered". Wholly above 1.1: it does not.

## Forecasts (from development on seed 321, so restatements rather than predictions)

| Quantity | Stand-alone note | Development | Forecast for seed 374 |
|---|---|---|---|
| U, clean | most misses undetectable | 0.63 [0.57, 0.68] | undecided, near the 2/3 line |
| Scan null, 95th pct, clean whole | 10.6 | 10.7 | about 11 |
| the same, correlated only | 58 | 52 | about 50 |
| the same, primary (edited) | 171 (unedited) | 132 unedited, 115 edited | about 115 to 130 |
| E2 rule | — | T* about 245; share over it under 2% on every window | achievable |
| T-shift ±60 ÷ T0 | (+120 s gave 3.5) | 1.10, 1.13 | wholly below 1.3: timing is not the main requirement |
| T-shift +120 ÷ T0 | 3.5 | 1.45 | about 1.4 |
| T-len120 ÷ T0 | 1.04 | 1.00 | about 1.0 |
| T-bounds ÷ T0 | 0.66 clean, 0.55 primary | 1.39 stiff, about 1.0 soft (60 engagements) | rule does not fire; no gain |
| T-det ÷ T0, clean | 1.0 | not yet run when this was written | within 1.1 |

## Known limits, stated beforehand

- The stiff limit penalty traps the damped solve (development: harm rising with stiffness, the
  truth inside every limit). H4 is therefore tested only as "limits by penalty inside this
  solve"; a null says nothing about limits imposed another way (spec 039's cut control carries
  the generator's priors and is scored beside).
- T-det-bounds uses the soft penalty.
- The references are told the true times: every ratio to T0 is against an oracle, not a bound.
- Thresholds under mismatch are in the plain solve's units, with the whitened units beside
  (amendment 6); the conversion is E2's null, not a derivation.
- The ownship-turn mask (2° a row) also flags scattered rows of course wander.
- The simulator's ranges are used by: T-bounds and T-det-bounds (speed and initial range limits),
  the cut control (the broadened manoeuvre prior), the fine-tuned regressors (trained on them).
  C″, C with edited bearings, the scan and T0 use none.
