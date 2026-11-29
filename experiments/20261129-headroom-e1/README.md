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

**What it supports.** About three fifths of C″'s misses carry too little evidence at the scored
row for a test at 25 to find, and about two fifths are there to be found: C″ misses 18% of the
detectable changes where the cut control misses 7%. Under the primary condition the gap on
detectable changes is 26% against 8%.

**What it does not.** "Detectable" is a threshold on an oracle's cost with the other changes
told and true times: a real detector faces a harder problem, so the detectable two fifths is an
upper limit on what a detector could add. The cut control's lower miss rate comes with false
declarations on held course (E2: 15% clean, 62% primary). 7 (clean) and 13 (primary) negative
costs were floored at zero.
