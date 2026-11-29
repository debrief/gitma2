# Spec 040 E1: are the changes C″ misses detectable? (seed 374, scored once)

**Question (H1).** Most of C″'s missed changes are undetectable, not missed.

**Data.** Fresh seed 374, MAN2 ranges, the first 500 engagements at 1° (1,185 true changes begun
by a scored row), clean and `all-central`. Omission costs: run `sl/e1-test` (46205809080, commit
7f4ee928). C″'s and C-with-edited-bearings' segmentations and the cut control's declared
manoeuvres: run `headroom/sl-e3-test` (46207968727, commit f6d95509). Decision record
`../20261129-headroom-decision/`. Tables by `scripts/research/sl_e1.py`:
[tables.md](tables.md) (registered thresholds: 25 clean, 115 primary),
[threshold-25/](threshold-25/tables.md), [white/](white/tables.md).

**Comparison written beforehand.** U = share of C″'s misses whose omission cost at the last
scored row is under the threshold (clean). Wholly above 2/3: no headroom in fewer misses; wholly
below 1/3: H1 rejected.

**Result.** U = 0.627 [0.581, 0.670] on 432 misses. **Undecided**: the interval contains 2/3
(upper limit 0.670). Forecast: undecided, near the line.

| | C″ | C, edited bearings | cut control |
|---|---|---|---|
| Clean: changes missed | 0.365 | 0.362 | 0.229 |
| of misses, detectable | 0.373 [0.330, 0.419] | 0.366 [0.319, 0.413] | 0.214 [0.167, 0.267] |
| of detectable changes, missed | 0.185 [0.161, 0.209] | 0.180 | 0.067 [0.050, 0.084] |
| of undetectable changes, missed | 0.866 [0.829, 0.902] | 0.869 | 0.681 [0.631, 0.730] |
| Primary (threshold 115): missed | 0.437 | 0.393 | 0.354 |
| of misses, detectable | 0.346 [0.304, 0.391] | 0.315 [0.271, 0.357] | 0.134 [0.101, 0.171] |
| of detectable changes, missed | 0.264 [0.233, 0.295] | 0.216 | 0.082 [0.062, 0.105] |

Beside it (registered, not decided):

- 74% of changes are detectable at their last scored row on clean data (57% under the primary
  condition at 115). Median cost 174 clean, 180 primary.
- Miss rate by cost, C″ clean: 0.94 under 10, 0.74 from 10 to 25, 0.34 from 25 to 100, 0.14 over
  100. Primary: 0.87, 0.62, 0.59, 0.27.
- Tolerance: the detectable share of C″'s misses is 0.43 / 0.37 / 0.31 at 60 / 120 / 240 s.
- With the whole window's cost, 0.54 [0.49, 0.59] of C″'s clean misses are detectable: about a
  sixth of the misses are "not yet", not "never".
- Whitened units at 25: 0.36 clean, 0.40 primary.
- Detectable share of C″'s clean misses by kind: course 0.39, speed 0.27, both 0.46; 0.56 where
  ownship's zig falls in the following leg against 0.29 where not; 0.50 under 8 km, 0.29 over 16.

**What it supports.** By the registered reading, between half and two thirds of C″'s misses are
under the threshold at the scored row, and the rest are there to be found: C″ misses 18% of the
detectable changes where the cut control misses 7%.

**Narrowed by the panel** (`../20261129-headroom-summary/review.md`):

- The reading point mixes "not yet" with "undetectable". Of the 432 clean misses, 40 were still
  in progress at the row and 58 had ended under 5 minutes before; U is 1.00 and 0.90 there, 0.75
  from 5 to 15 minutes and 0.48 beyond. Among misses with at least 5 minutes of bearings after
  the change, U = 0.54 (n 334) (`../20261129-headroom-summary/supplement.md`, post hoc).
- U turns on conventions: 0.43 / 0.63 / 0.71 at thresholds 10 / 25 / 50; 0.57 / 0.63 / 0.69 at
  tolerances 60 / 120 / 240 s; 0.46 on the whole window. "Undecided" is the outcome; the point
  estimate is below the 2/3 line and the interval crosses it by 0.003 to 0.007 depending on the
  bootstrap seed. For the cut control U = 0.786 [0.734, 0.834], wholly above 2/3.
- "Detectable" is a single-omission cost with the other changes told at their true times; it is
  not additive (spec 017) and has solver noise near the threshold (7 and 13 negative costs).
- Under the primary condition the threshold 115 is the *edited* scan's null, while the cost is
  on unedited bearings (whose null is 129): detectable shares there lean high. And C″ declares
  three false transitions a row there (E2), so chance overlap inside ±120 s is substantial: its
  miss rate (0.437) is understated and "of detectable, missed 0.264" is a lower limit. The
  matching is not one to one.
- 18% against 7% compares systems that also differ in arc model, prior and search.
- A solve that fails at a row is recorded as "not begun" and the change is read at an earlier
  row or dropped; not counted in this record.
- Primary, of undetectable changes missed: 0.670 (C″), 0.630 (edited), 0.717 (cut control).

**What it does not.** The cut control's lower miss rate comes with false declarations on held
course (E2: 15% clean, 62% primary).
