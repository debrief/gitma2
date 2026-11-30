# Spec 042, first development step (spent seeds 321 and 375): the stop rule fires

> **Corrected after review** ([review.md](review.md)). Every number below reproduced. The
> explanation I first gave for the result did not: I wrote that the gate fails under the two
> mixes because nothing sees their slow bias. A reviewer showed that it fails there on the
> **untold bearing sd** (both mixes draw the true sd up to 1.5 times the stated one), which no
> document of this spec had named and no condition isolated. The sections below are corrected;
> a second development step with an estimate of the error's size follows in
> `../20261130-gc-dev2/`.

**Question.** Can a scan gate whose threshold follows the row's own estimate of the bearing
errors, with a last look at "no manoeuvre", bring the cut control's false manoeuvres on quiet
targets well under the hardened control's (spec 041) for a small, bounded cost on manoeuvring
targets?

**Answer on development data, for this grid: no.** Among 216 settings, 16 and the cut control
itself keep the range cost within 3% of the cut control on all six manoeuvring conditions. The
best of them
leaves a false manoeuvre on 0.247 of quiet targets under the primary condition and 0.229 under
the same mix without outliers; the hardened control's rate is 0.301 and the stop rule's line was
half of that. By the stop rule the fresh seed (376) is **not generated**. Nothing here is a
registered test: both seeds are spent.

The stop rule has three wordings (the kickoff: the primary condition, "under 3%"; the protocol
and the code: the worse of the two mixes, at most 1.03; the spec states none). It fires under
each, and still fires with the cost line at 1.05 (0.224 against 0.151).

Tables: [tables.md](tables.md), from [summary.json](summary.json) by
`scripts/research/gc_eval.py`. Every system is read from one stored search per estimate
(`tma2-hcut`), so every difference is paired on the same search.

## Data

| | seed 321 | seed 375 |
|---|---|---|
| manoeuvring, clean and primary | 300 engagements (`sl/hc-dev-man`, 46243329858) | 500 (`sl/hc-post-man`, 46297902461) |
| manoeuvring, outliers, correlated, slow bias | | 300 each (`sl/gc-dev-man`, 46319705290) |
| manoeuvring, primary without outliers | | 300 (`sl/gc-dev-cbs-man`, 46320173279) |
| held course, clean, outliers, correlated, primary | 297 (`sl/hc-dev-held`, 46243323389) | 297 (`sl/hc-post-held`, 46297896885) |
| held course, slow bias | | 297 (`sl/gc-dev-held`, 46319705536) |
| held course, primary without outliers | | 297 (`sl/gc-dev-cbs-held`, 46320173605) |

Conditions: `configs/gc/conditions.json`. Grid and rules: `configs/gc/protocol.json`, written
before the single-kind and no-outlier runs were read. The grid on clean and primary data had
been looked at in exploration (research R4).

## What the selection rule returned

**Gate 15, raised to 115 where the estimated correlated share is at least 0.2; no last look.**

| Quiet targets given a false manoeuvre | cut control | hardened | selected gate | gate − hardened, paired |
|---|---|---|---|---|
| clean | 0.187 | 0.005 | 0.010 | +0.005 [−0.003, +0.015] |
| outliers | 0.214 | 0.030 | 0.042 | +0.012 [−0.002, +0.025] |
| correlated | 0.301 | 0.010 | 0.000 | −0.010 [−0.019, −0.003] |
| slow bias | 0.542 | 0.111 | 0.290 | **+0.178 [+0.131, +0.226]** |
| primary | 0.608 | 0.301 | 0.247 | −0.054 [−0.081, −0.029] |
| primary without outliers | 0.630 | 0.286 | 0.229 | −0.057 [−0.098, −0.020] |

| Range on manoeuvring targets, ÷ cut control | hardened | selected gate |
|---|---|---|
| clean | 1.054 [1.032, 1.078] | 1.029 [1.015, 1.044] |
| outliers | 1.062 [1.029, 1.101] | 1.028 [1.007, 1.054] |
| correlated | 1.029 [0.993, 1.066] | 1.021 [0.992, 1.053] |
| slow bias | 1.024 [0.990, 1.058] | 1.025 [1.006, 1.051] |
| primary | 1.055 [1.025, 1.087] | 1.024 [1.009, 1.039] |
| primary without outliers | 1.069 [1.024, 1.119] | 1.021 [0.997, 1.047] |

It is cheaper than the hardened control on clean data, with outliers and under the two mixes
(not under slow bias or correlation alone), and it is worse under slow bias alone by 18 points
in false rate and by 11% in course and 16% in speed error on those quiet targets. Its edge under
the mixes is thin: by seed the paired difference under the primary condition is −0.027
[−0.061, +0.003] on 321 and −0.081 on 375, and by scored moments it is 0.200 against 0.209. Its
worst cost sits at the edge of the selection line (clean 1.018 on seed 321, 1.036 on 375). It
is not what the spec asked for.

## Why: what the row's own estimates see

| quiet targets | a wild bearing edited | correlated share ≥ 0.2 | the scan's 95th percentile |
|---|---|---|---|
| clean | 0.04 | 0.22 | 10 |
| outliers | 0.97 | 0.17 | 12 |
| correlated | 0.00 | 1.00 | 50 |
| slow bias | 0.03 | 0.21 | 34 |
| primary | 0.97 | 0.78 | 88 |
| primary without outliers | 0.04 | 0.79 | 84 |

1. **The wild-bearing flag marks the wrong thing.** After editing, outliers leave the scan's null
   where clean data has it (12 against 10), so a raised threshold there buys little (0.042 to
   0.005 false with outliers alone) and costs 13% in range on manoeuvring targets. In
   exploration on clean and primary data only, this flag looked like the answer (0.06 false
   under the primary condition; 0.04 with either flag): it fired on that condition's outliers.
   With the outliers taken out of the mix the same setting leaves 0.52 false. The reviewer's
   reading of why it worked there: it covered the engagements with a large untold sd, which the
   correlation flag drops (below).

   | gate 15 / 115 where | false, primary | false, primary without outliers | cost, outliers alone |
   |---|---|---|---|
   | a wild bearing was edited | 0.061 | 0.522 | 1.128 |
   | correlated share ≥ 0.2 | 0.247 | 0.229 | 1.028 |
   | either | 0.042 | 0.192 | 1.129 |

2. **The correlation flag works for correlation.** Under correlated errors alone the gate
   leaves no false manoeuvre for a 2% cost. But it also fires on 22% of clean moments, which is
   where most of the 3% clean cost comes from (the reviewer checked: the gate at 15 alone costs
   1.003; the raise blocks a further 2.2% of rows, each about 2.7 times worse). The estimate
   uses the whole history (median 52 minutes) at lags of 10 to 120 s, so this is not a short-
   history effect. And it misses 22% of primary moments.
3. **Slow bias alone is unseen.** A drift of 0.5° with a 30-minute correlation time leaves no
   wild bearing and no correlation at lags up to two minutes, and it lifts the scan's null to 34
   by itself. That much stands.
4. **Under the mixes the miss is the untold sd, not the bias** (the reviewer's finding; my
   first account was wrong and untested). Held course, seed 375, primary condition, by the true
   sd over the stated one:

   | true ÷ stated sd | engagements | scan, 95th percentile | cut control | hardened | selected gate | gate 115 |
   |---|---|---|---|---|---|---|
   | under 0.9 | 93 | 49 | 0.269 | 0.022 | 0.000 | 0.000 |
   | 0.9 to 1.1 | 78 | 51 | 0.462 | 0.115 | 0.013 | 0.000 |
   | 1.1 to 1.3 | 78 | 86 | 0.962 | 0.590 | 0.385 | 0.038 |
   | 1.3 to 1.5 | 48 | 109 | 1.000 | 0.875 | 0.917 | 0.104 |

   Where the stated sd is about right the mix's null equals correlation alone (51), so the bias
   adds nothing inside the mix. 98% of the selected gate's false moments are on rows whose
   estimated share is under 0.2: spec 016's estimate fixes the total variance at the stated sd,
   so a larger true sd reads as "no correlation" and the gate keeps its low threshold exactly
   where it most needs the high one. The same holds for spec 041's hardened control: 88 of its
   99 false engagements on this seed have a true sd more than 1.1 times the stated one.

## What following would be worth: a gate told the condition

One threshold everywhere, read per condition (so, a gate that knows which condition it is in):

| quiet targets given a false manoeuvre (range cost) | gate 15 | gate 25 | gate 60 | gate 90 | gate 115 |
|---|---|---|---|---|---|
| clean | 0.010 (1.003) | 0.000 (1.026) | 0.000 (1.063) | 0.000 (1.088) | 0.000 (1.113) |
| outliers | 0.042 (1.011) | 0.020 (1.026) | 0.012 (1.077) | 0.005 (1.109) | 0.005 (1.147) |
| correlated | 0.258 (1.001) | 0.202 (1.004) | 0.029 (0.994) | 0.000 (1.004) | 0.000 (1.021) |
| slow bias | 0.327 (1.005) | 0.141 (0.997) | 0.013 (1.041) | 0.000 (1.055) | 0.000 (1.082) |
| primary | 0.554 (1.002) | 0.485 (1.003) | 0.192 (1.009) | 0.069 (1.018) | 0.034 (1.025) |
| primary without outliers | 0.562 (1.003) | 0.475 (1.005) | 0.189 (1.011) | 0.061 (1.013) | 0.024 (1.019) |

Told the condition, a gate could hold every condition at 3.4% false or under for a cost of 4.1%
or less (15 on clean data, 25 with outliers, 90 under correlation, 60 under slow bias, 115 under
the mixes). These are in-sample picks from five thresholds; chosen on one seed and read on the
other they give 1 to 4%. Where the errors are large a high threshold is cheap against the cut
control (2 to 3% under the mixes); where they are not, it is dear (11 to 15% on clean data and
outliers). The table is not a ceiling, and the condition is the wrong unit: inside the primary
condition the threshold needed runs from 60 to above 115 with the true sd. What it does show is
that the gate has room if the row knew the size of its errors, and that the two estimates the
control has do not tell it.

## What the grid does offer

- **A setting at or within a point of the hardened control everywhere in false rate, and better
  under the mixes**: last
  look 3 with gate 25 / 115 where the share is at least 0.2. False: 0.000, 0.019, 0.000, 0.114,
  0.224, 0.212 (hardened: 0.005, 0.030, 0.010, 0.111, 0.301, 0.286); cost 1.050, 1.044, 1.021,
  1.017, 1.039, 1.036 (hardened: 1.054, 1.062, 1.029, 1.024, 1.055, 1.069). It is behind the
  hardened control in course under the primary condition (1.02) and in false moments under slow
  bias (0.068 against 0.055). In-sample, chosen after looking; a description of the grid, not a
  result.
- **The last look alone** (margin 5): 0.002, 0.029, 0.012, 0.168, 0.337, 0.343 for 1.010,
  1.011, 1.005, 1.008, 1.028, 1.032. Near the hardened control's false rates on clean data,
  outliers and correlation at a fifth of its cost there, and a few points behind it under slow
  bias and the mixes. It does not need the quiet probability of 0.5.
- **A trade, if one is wanted**: gate 115 everywhere leaves 0.034 under the primary condition
  and nothing under slow bias, for 11% on clean data and 15% with outliers alone.

## Limits

- Development data. The selected setting is the best of 216 on these engagements; its figures
  are optimistic. The stop rule's verdict runs against that optimism, but the sizes are not test
  results.
- **The stop rule and the decision rule disagreed.** "Gate 15 / 115 where either flag" meets
  both clauses of the spec's decision rule in-sample (primary false 0.042 against 0.301; cost
  1.030 clean, 1.026 primary) and holds across the two seeds. The stop rule kept it from a fresh
  seed because it leaves 0.19 without outliers and costs 13% with outliers alone. That was the
  right call, and it shows the decision rule was defective: it read one mix.
- The grid on clean and primary data was seen before the selection rule was written. Of the
  rule's two additions after that look, the cost on every condition is what changed the answer
  (it excludes the wild-bearing flag); taking the worse of the two mixes changed nothing within
  the line.
- Outliers, correlation, slow bias and the no-outlier mix are one seed each, manoeuvring and
  held (297 to 300 engagements), and that seed is the dearer one where two exist.
- One error family at central severities; one generator; the cut control was built on it. The
  flags' thresholds are a coarse grid. A continuous threshold in the stored share was checked by
  the reviewer and does not help (the misses have share 0).
- The hardened control read from these paths is at 0.301 under the primary condition (0.269 on
  seed 321, 0.333 on 375); spec 041's quoted figure on seed 375 from its own searches was 0.320.
- The cost is a geometric mean over engagements and a tail: its median is 1.00 in every
  condition, the 5% two-sided trimmed mean is 1.00 to 1.01, and the ten worst engagements carry
  most of it. Course and speed costs are in `tables.md` (speed 1.031 without outliers).
- Not run in this step: the reading by thirds of the range bound, the systems beside (FR-013)
  and the one-to-one matching (FR-015). The exploration scripts behind research R2 are scratch
  and not committed; R2's sentence about the slow bias is withdrawn.
- `tables.md` and `summary.json` are from `gc_eval.py` at commit 683af508; the script has since
  gained the second step's columns.
- The cost of an estimate is unchanged (14 to 22 s on manoeuvring targets, 7 to 14 s on held
  course).
- Nothing is carried: C″ stands.

## Reproducing

```bash
uv run python scripts/research/gc_eval.py --man <hc-dev-man> <hc-post-man> <gc-dev-man> <gc-dev-cbs-man> \
  --held <hc-dev-held> <hc-post-held> <gc-dev-held> <gc-dev-cbs-held> \
  --man-pack 321=<pack> --held-pack 321=<pack> --out experiments/20261129-gc-dev
```

The directories are the results branches `results/sl-<name>-<run id>` (fetch with
`scripts/research/sl_fetch.py`); the seed 321 records predate the tool's storing ownship's
position and take it from a pack regenerated from seed 321 (`configs/man2-ranges.json` and
`configs/regress/held-course-ranges.json`, count 900).
