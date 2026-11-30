# Spec 042, second development step: review 3 (reproduction and method)

Record reviewed: `experiments/20261130-gc-dev2/` at commit 7780f75c. Nothing in the repository
was changed. My scripts and outputs are in
`/tmp/claude-0/-home-user-gitma2/ff663f47-91bc-55ce-b843-745389e675e2/scratchpad/rev3/`
(`load.py` is an independent loader, walk, gate, last look and cost; `a1.py` to `a5.py` are the
readings quoted below).

## Verdict

**Approve with findings.** Every number reproduces, the code is causal and does what the
protocol says, and the stop is the rule's output. But the README's interpretation needs three
corrections before anyone decides on it:

1. "Would probably pass the decision rule on a fresh seed" is not supported (finding 1).
2. The stop is the 3% line's, not the gate's: it does not fire at 4% or 5% (finding 2).
3. "The gate treats a symptom; the search runs at the stated sd" is a fifth untested
   explanation, half right at best (finding 3).

## What reproduces

- Re-running the stated command gives a `tables.md` and a `summary.json` **byte-identical** to
  the record's.
- Independent re-implementation (no `gc_eval`, `hc_eval` or `follow` code): all 21 false rates
  of the three systems on the seven conditions, the per-seed rates, all seven range costs of the
  selected setting and of the hardened control, the course costs, medians and twice-as-bad
  shares, the held-course error ratios (0.775 / 0.861; course 0.803 / 0.761), and all twelve
  rows of the "by true sd" tables match to three decimals.
- "96 of the 100 false engagements" is exact (100 false under the primary condition, 96 with a
  true sd over 1.1 times the stated one, of 233 such engagements). The hardened control: 164 of
  179.
- Grid: 111 distinct settings = 3 last-look values × (1 bare + 2 × 3 × (3 A + 1 B + 2 C)); 54 A,
  18 B, 36 C, 3 bare. As the protocol says. Eight within the line, one of them the cut control.
- Selection and stop: `max(false primary, false without outliers)` = 0.168 against
  0.5 × 0.3013 = 0.1507. No engagement is dropped for a missing path; three held-course
  engagements a run with a target change are excluded consistently.
- `error_state` is causal: replacing every bearing and ownship position after row k with
  garbage changed nothing on 664 rows checked. It reads the stated sd, the bearings and the
  valid mask up to k, nothing else. My own second-difference estimate equals `scale.json` on all
  5,461 rows checked (four runs). The stored share recomputed from the regenerated bearings
  equals the record's on the rows sampled, so the bearings are the runs'.
- The truth (`_sigma_ratio`) rides in the same `scale.json` and is attached to engagements by
  `gc_eval.load`, but only the `by_sd` table reads it; `flagged`, `statistic` and `declare` read
  `share`, `edited`, `scale`, `rise` and the scan only.
- Git and file times support "protocol committed before evaluation": protocol f2a84895 at
  23:56:29, amended b478b5e1 at 23:58:27; the first `scale.json` (an input every setting needs)
  was written at 23:59:30; evaluator 2189fe61 at 00:02:51; record at 00:16 to 00:18. The
  amendment's diff is the estimate's definition and family C only; the grid levels, lines and
  rules did not move. (History cannot show that nothing was looked at in memory; the timing
  leaves three minutes.)

## Findings

### 1. Major. "Would probably pass this setting on a fresh seed" is not supported

The decision rule's cost clause needs the interval of gate ÷ cut control wholly below 1.05 on
clean and on primary manoeuvring data. Here, pooled over 800 engagements, the upper limits are
1.040 and 1.043. A fresh seed will not have 800.

| | clean | primary |
|---|---|---|
| pooled, n = 800 | 1.025 [1.010, 1.040] | 1.022 [1.004, 1.043] |
| seed 321, n = 300 | 1.022 [1.002, 1.047] | **1.032 [1.006, 1.064]** |
| seed 375, n = 500 | 1.026 [1.008, 1.046] | 1.017 [0.990, 1.043] |
| resampled to n = 300 | [1.003, 1.052] | [0.990, 1.055] |

Taking the in-sample means as the truth (they are optimistic: best of 111), the chance that
both intervals fall below 1.05 is about **0.23 at 300 engagements a condition** (the spec's
stated size), 0.42 at 500 and 0.65 at 800. On seed 321 alone the clause already fails. The
gain clause would pass almost surely (−0.13 on both mixes). So the likely outcome on a fresh
seed is "gain, cost not bounded", not "gated preferred". The spec's own Assumptions say a cost
near 4% will read "not bounded" at 300.

The cost is also a tail: the ten worst engagements carry 76% of the mean log ratio on clean
data and 92% under the primary condition, so the test's cost figure will be decided by a
handful of engagements.

### 2. Major. The stop is the 3% cost line's; the README does not say so

From `summary.json`'s grid:

| selection cost line (every condition) | settings within | pass the stop line | best worse-mix false rate |
|---|---|---|---|
| 1.03 (registered) | 8 | 0 | 0.168 |
| 1.04 | 30 | 5 | 0.114 |
| 1.05 | 61 | 18 | 0.079 |
| 1.03 on clean and primary only | 30 | 7 | |

The first step's README said its stop "still fires with the cost line at 1.05". This one does
not, and the README is silent on it; a reader will carry the first step's robustness over. The
stop here turns on a line the author chose (3% on points, on all seven conditions) that is
stricter than the spec's decision line (5% on intervals, two conditions).

Related, and wrong as written: the README says the scale ≥ 1.2 row is "inside the 5% decision
line". On points, yes (1.033, 1.027). In the rule's terms, no: its clean interval is 1.033
[1.016, 1.052] pooled, and [1.010, 1.061] and [1.011, 1.059] by seed.

### 3. Major. "The gate treats a symptom; the search runs at the stated sd" is untested and incomplete

What the data support:

- The cut control's false rate rises with the true sd when nothing else is wrong. Untold sd
  alone, seed 375, paired with the same engagements under clean bearings: at 1.3 times and over,
  0.562 against 0.167 clean, difference +0.396 [+0.250, +0.542].
- Inside the primary mix it rises even where the correlation correction is on. False moments of
  the cut control on rows whose search used the effective sd: 0.124 (under 0.9), 0.229 (0.9 to
  1.1), 0.661 (1.1 to 1.3), 0.821 (over 1.3).

What contradicts or complicates it:

- **The dependence is not one-sided.** Under an untold sd alone the cut control is also worse
  where the stated sd is too *large*: 0.301 under 0.9 against 0.179 at 0.9 to 1.1 (README's own
  table, not remarked on). Paired with the same engagements clean: +0.108 [0.000, +0.215];
  under 0.75 it is 0.407 against 0.185 clean (27 engagements). On those rows spec 016's share
  estimate reads "correlated" on 98% of moments (an overstated sd looks like correlation), and
  the search runs at an sd inflated further. So the search is run at the wrong sd in both
  directions, and "larger true sd" is not the whole story. Borderline in size; it is there in
  the table and should be named.
- **In the mix, two things fail together.** Where the true sd is over 1.3 times the stated one
  the share reads under 0.2 on 91% of moments, so the search loses its correlation correction
  (an effective sd about 2.5 times the stated one for this mix) as well as the factor of 1.3 to
  1.5. A search "given the estimated sd" repairs the smaller of the two unless the share
  estimate is repaired too, and the joint fit of scale and share was the thing that failed its
  synthetic check.
- **The remedy's best case is readable from the record and is not in it.** Where the stated sd
  is about right (0.9 to 1.1) under the primary condition, the cut control is still at 0.467,
  the hardened control at 0.066 and this gate at 0.012. That is the most a perfectly known sd
  could give the search. The estimate is not perfect: √scale ÷ true sd has a log sd of 0.12
  under an untold sd alone and 0.135 under the primary condition (10th to 90th percentile 0.88
  to 1.18 in the upper bands), against bands 0.2 wide in which the false rate goes from 0.47 to
  0.94.

What the gate's remaining failures are, by row (primary, both seeds, selected setting; 255 false
moments):

| row state | rows | false moments | share of its false moments |
|---|---|---|---|
| unflagged, true sd over 1.1 | 211 | 172 (rate 0.815) | 0.67 |
| flagged by scale only, true sd over 1.1 | 298 | 54 (0.181) | 0.21 |
| flagged by share, true sd over 1.1 | 408 | 18 (0.044) | 0.07 |
| true sd at most 1.1 | 1,412 | 11 | 0.05 |

Two thirds are a flag that did not fire (93% of those have a scan under 90), a fifth a
threshold of 90 under a null of about 130. A flag that always fired, with gate 90 and last
look 3, leaves 0.066. That is a flag-and-threshold account, which the README gives correctly in
its "where" section; the "symptom" sentence in the summary goes beyond it. The README's claim
that the remaining failures sit where the true sd is over 1.1 times the stated one is
supported.

### 4. Moderate. The stop is reported as "by a hair" from the favourable side only

- With the setting held fixed, an engagement bootstrap of `max(false) − half hardened` gives
  +0.018, sd 0.013, 95% [−0.006, +0.046]; it is under zero in 6.5% of resamples. The miss is
  10.5 engagements of 594. "By a hair" is fair as far as that goes.
- The README quotes seed 375 alone (0.165 against 0.167: half an engagement under). It does not
  quote seed 321 alone: **0.172 against 0.135**, a clear miss. Both or neither.
- Selected on seed 375 alone (all seven conditions) the rule picks the same setting and it
  passes that seed's line by 0.002; read on seed 321 it misses by 0.037 and its primary cost is
  1.032, over the selection line. Selected on seed 321 alone the rule picks a family C setting
  (0.088) that on seed 375 costs 1.045 with outliers alone.
- The Limits section does say that a second design on the same seeds has no forecast value.
  The summary paragraph ("not quite", "the miss is 0.017") does not, and that is the paragraph
  that will be quoted. The selection is the best of 111 with a worst cost of 1.025 against a
  line of 1.03, so the true miss is more likely larger than smaller.

### 5. Moderate. The scale's excess on clean data is geometry, as claimed, and the README undersells how much and where

I split each row's scale into the errors alone (same rows, same editing, the true bearing
subtracted) and the rest. Clean data, seed 375:

| | errors alone: median | ≥ 1.2 | ≥ 1.7 | scale as used: median | ≥ 1.2 | ≥ 1.7 |
|---|---|---|---|---|---|---|
| held course | 1.01 | 0.06 | 0.000 | 1.10 | 0.33 | 0.072 |
| manoeuvring | 1.01 | 0.05 | 0.000 | 1.15 | 0.42 | 0.123 |

Sampling alone would flag 5 to 6% of clean moments at 1.2 and none at 1.7. Everything else is
the bearing's own curvature at lags of 80 to 120 s. So the claim holds. What is missing:

- It is strongly range-dependent. Manoeuvring, clean: under 5 km the median scale is 1.51 and
  40% of moments read 1.7 or more; beyond 20 km 1.08 and 3%. Held course: 1.39 and 22% against
  1.07 and 3%. It also falls with history length (≥ 1.7: 24% under 200 rows, 3% over 400).
- So on clean data the flag at 1.7 fires on close, fast-geometry rows: the rows where the
  solution is best determined and a real manoeuvre is most visible. That is where the gate's
  clean cost is being paid.
- This contamination is deterministic and removable (differences of residuals from the fitted
  track, or a curvature term), unlike sampling noise. The README presents it as the price of the
  estimate. It is the price of this estimate, and nothing in the step tried a better one. The
  whole grid, the stop included, is conditional on an estimator that reads 1.2 or more on a
  third of clean moments for a reason that could be taken out.
- "A third of clean moments read 1.2 or more" is the quiet-target figure; on manoeuvring
  targets, where the cost is paid, it is 0.42 to 0.45.
- Under correlated error the scale is biased low by construction: at lags of 80 to 120 s with a
  60 s correlation time a half-correlated error reads about 0.88 of its variance (table:
  correlated median 0.97 against clean 1.11). So in the mixes a flag at 1.7 needs a true sd of
  about 1.32 times the stated one; it cannot fire in the 1.1 to 1.3 band except by noise, which
  is the 17% the README reports. "About the total error variance" in the protocol is not true
  for this mix.

### 6. Moderate. The decision rule is still defective in the way the first review found

It now reads both mixes. It still does not read slow bias alone, where this gate is worse than
the hardened control by 10 points (+0.098 [+0.051, +0.141]) and worse in error on those quiet
targets (course 0.803 against 0.761). A setting could be "gated preferred" while being the
worse system under one of the seven conditions, with that fact "beside". The first step's
lesson was that a rule reading too few conditions passes hollow settings. Option (ii) below
inherits this.

### 7. Minor. Comparison with the hardened control

- Not like for like in tuning: the hardened control was chosen on seed 321 from spec 041's grid
  without these estimates; this gate is the best of 111 on both seeds. The paired −0.133 is
  −0.097 on seed 321 (where the hardened control was tuned) and −0.168 on seed 375.
- "Cheaper by 2 to 6% in range in every condition but slow bias": the points are 0.944 to
  0.976, but under correlation alone it is not separated (0.976 [0.951, 1.003]).
- "Level elsewhere" in false rate: under correlation alone the gate is separated below
  (−0.010 [−0.019, −0.003]); harmless.
- The stop line is half of the hardened control's *primary* rate only, pooled over two seeds,
  while the without-outliers rate it is compared with comes from seed 375 alone.

### 8. Minor. Reproducibility of the README's own tables

- The estimate table (scale by true sd) is not in `tables.md` or `summary.json`; it comes from
  an uncommitted scratch script (`x9.py`) that does not exclude the three engagements with a
  target change. With them excluded, as everywhere else: 1.53 and 0.28 (README 1.52, 0.27) in
  the untold-sd 1.1 to 1.3 row, 1.39 and 0.72 (README 1.38, 0.73) under the primary condition.
  No conclusion moves. The per-seed figures are also scratch-only.
- `test_error_state_reads_an_untold_sd` uses a straight-line bearing; nothing tests the
  estimate on curved geometry, which is where it fails, nor that it ignores rows after k.
- `gc_eval.load` silently skips the merge for a condition absent from `scale.json`; a family A
  to C setting then raises a `KeyError`, so it cannot pass silently. Fine.

## What the README omits that a careful reader needs

1. That the stop does not fire with the cost line at 4% or 5% (finding 2).
2. Seed 321's own line (0.172 against 0.135) beside seed 375's.
3. The chance the decision rule's cost clause passes at the spec's sample size (about a
   quarter at 300).
4. The scale's range dependence on clean data and that its excess is removable geometry.
5. The cut control's higher false rate where the stated sd is too *large* under an untold sd
   alone, and that the share estimate reads 98% "correlated" there.
6. The best case for a search told the sd, from the 0.9 to 1.1 band: cut control 0.47, hardened
   0.07, this gate 0.01 under the primary condition.
7. That under slow bias the decision rule would not see the gate's loss.

## The three next steps

**(i) Stop and write up.** Supported. The record shows: the first review's cause was right; a
size estimate takes the gate from 0.25 to 0.17 at no more cost; the line was not reached;
slow bias is untouched; the failures are a flag that does not fire in the 1.1 to 1.3 band.
Main risk: stopping on a line (3% on every condition) that is the author's and that decides
the outcome, with an estimator known to be contaminated in a removable way. The write-up must
say the stop is conditional on both, or it will be read as "following does not work".

**(ii) Overrule the stop and register the selected setting on a fresh seed.** Weakly supported.
The gain clause would pass. The cost clause would more likely fail than pass at 300 to 500
engagements a condition, giving "gain, cost not bounded" for a setting that leaves one quiet
target in six with a false manoeuvre under the primary condition and is worse than the
hardened control under slow bias. Main risks: spending seed 376 on a result that is forecast
(a restatement, not a test) and is not a real-time candidate either way; and overruling a
pre-set stop after seeing that it missed narrowly, which is the departure spec 015's panel
warned against. If it is done, the test needs at least 800 manoeuvring engagements on clean
and primary data, the rule must read slow bias, and the setting must be fixed before the seed
exists.

**(iii) Give the search an estimated sd.** The direction is supported (the cut control's false
rate tracks the true sd with and without the correlation correction), the size of the prize is
not. Risks, in order:

1. The best case is the 0.9 to 1.1 band, where the search alone is still at 0.47 false under
   the primary condition; it removes the need for neither the gate nor the last look.
2. The estimate is ±12 to 14% in sd against bands 20% wide, biased up by a third of clean
   moments reading 1.2 or more from geometry (so a clean-data cost is to be expected, largest
   at short range), and biased down under correlation.
3. In the mix the larger loss is the correlation correction switching off, so the share
   estimate must be made scale-free at the same time, and that joint fit has already failed
   once.
4. It needs new searches for every setting, on seeds already used for two designs.

If (iii) is chosen, do the cheap part first on stored data: fix the estimate's geometry
contamination and re-read this grid (no new searches), and run one oracle search told the true
sd and the true share on the spent held-course engagements to measure the ceiling before
building the estimator into the search.
