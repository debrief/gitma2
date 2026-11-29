# Spec 042: development on spent seeds 321 and 375. The stop rule fires

**Question.** Can a scan gate whose threshold follows the row's own estimate of the bearing
errors, with a last look at "no manoeuvre", bring the cut control's false manoeuvres on quiet
targets well under the hardened control's (spec 041) for a small, bounded cost on manoeuvring
targets?

**Answer on development data: no, and the reason is specific.** Among 216 settings, 17 keep the
range cost within 3% of the cut control on all six manoeuvring conditions. The best of them
leaves a false manoeuvre on 0.247 of quiet targets under the primary condition and 0.229 under
the same mix without outliers; the hardened control's rate is 0.301 and the stop rule's line was
half of that. By the rule written in the kickoff the fresh seed (376) is **not generated** and
this is the result. Nothing here is a registered test: both seeds are spent.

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

It is cheaper than the hardened control and a little better under the two mixes, and it is
worse under slow bias alone by 18 points. It is not what the spec asked for.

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
   where clean data has it (12 against 10), so a raised threshold there buys nothing and costs
   13% in range on manoeuvring targets with outliers alone. In exploration on clean and primary
   data only, this flag looked like the answer (0.04 false under the primary condition): it was
   keying on that condition's outliers. With the outliers taken out of the mix the same setting
   leaves 0.52 false.

   | gate 15 / 115 where | false, primary | false, primary without outliers | cost, outliers alone |
   |---|---|---|---|
   | a wild bearing was edited | 0.061 | 0.522 | 1.128 |
   | correlated share ≥ 0.2 | 0.247 | 0.229 | 1.028 |
   | either | 0.042 | 0.192 | 1.129 |

2. **The correlation flag works for correlation.** Under correlated errors alone the gate
   leaves no false manoeuvre for a 2% cost. But it also fires on 22% of clean moments (the
   estimate is noisy on 5 to 20 minutes of bearings), which is where most of the 3% clean cost
   comes from, and it misses 22% of primary moments.
3. **Nothing sees the slow bias.** A drift of 0.5° with a 30-minute correlation time leaves no
   wild bearing and no correlation at lags up to a minute, and it lifts the scan's null to 34 by
   itself. Normalising the statistic by the estimated effective sd, by its own median, or after
   projecting out an offset and drift did not separate it from a manoeuvre either (research R2).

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

Told the condition, a gate could hold every condition at 3% false or under for a cost of 4% or
less (15 or 25 on clean data and outliers, 90 under correlation, 60 under slow bias, 115 under
the mixes). Where the errors are large a high threshold is cheap (2 to 3% under the mixes);
where they are not, it is dear (11 to 15% on clean data and outliers). So the gate is not the
limit. **Telling the conditions apart from the bearings is**, and the two estimates the control
has do not do it.

## What the grid does offer

- **A setting no worse than the hardened control anywhere, and better under the mixes**: last
  look 3 with gate 25 / 115 where the share is at least 0.2. False: 0.000, 0.019, 0.000, 0.114,
  0.224, 0.212 (hardened: 0.005, 0.030, 0.010, 0.111, 0.301, 0.286); cost 1.050, 1.044, 1.021,
  1.017, 1.039, 1.036 (hardened: 1.054, 1.062, 1.029, 1.024, 1.055, 1.069). In-sample, chosen
  after looking; it is a description of the grid, not a result.
- **The last look alone** (margin 5): 0.002, 0.029, 0.012, 0.168, 0.337, 0.343 for 1.010,
  1.011, 1.005, 1.008, 1.028, 1.032. Near the hardened control's false rates on clean data,
  outliers and correlation at a fifth of its cost there, and a few points behind it under slow
  bias and the mixes. It does not need the quiet probability of 0.5.
- **A trade, if one is wanted**: gate 115 everywhere leaves 0.034 under the primary condition
  and nothing under slow bias, for 11% on clean data and 15% with outliers alone.

## Limits

- Development data. The selected setting is the best of 216 on these engagements; its figures
  are optimistic. The stop rule's verdict runs against that optimism, so it is the safer
  reading, but the sizes are not test results.
- The grid on clean and primary data was seen before the selection rule was written. The rule's
  two additions after that look (cost on every condition; the worse of the two mixes) are what
  changed the answer.
- Slow bias and the no-outlier mix are one seed (297 and 300 engagements).
- One error family at central severities; one generator; the cut control was built on it. The
  flags' thresholds (edits ≥ 1 or 2; share ≥ 0.2 or 0.4) are a coarse grid.
- The hardened control read from these paths is at 0.301 under the primary condition (two seeds
  pooled); spec 041's quoted figure on seed 375 from its own searches was 0.320.
- The cost is a geometric mean over engagements. Its median is 1.00 in every condition and 1 to
  2% of engagements are twice as bad.
- Not built: an estimate of slow drift; a correlation estimate with fewer false flags; the
  flags as a continuous threshold. The cost of an estimate is unchanged (about 20 s).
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
