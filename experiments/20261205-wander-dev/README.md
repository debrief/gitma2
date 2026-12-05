# Spec 052, US1: real course wander (development)

Development work. No seed is used: only spec 049's development tracks (12 days, 1,096 two-hour
periods, 422 vessels). Nothing here is a registered result.

Made by `scripts/research/wander_char.py` (`PYTHONPATH=src python
scripts/research/wander_char.py --out experiments/20261205-wander-dev --sims 1000`). Every figure
below is in `summary.json`.

## What was measured

- **Quiet periods.** Spec 049's registered rule (`real.segment.derive`) derives each period's
  manoeuvres. 614 periods (56%) have none.
- **Quiet stretches.** These are the parts of every period between derived manoeuvres, kept 60 s
  clear of each manoeuvre and at least 20 minutes long. There are 1,398 of them, 1,992 hours in
  all.
- **Sampling.** The course is the smoothed track's, sampled at 30 s.

## Findings

- **Course range on quiet periods** (degrees):

  | Window | Median | 90th percentile |
  |---|---|---|
  | 30 min | 3.1 | 21.5 |
  | 60 min | 5.4 | 32.8 |
  | 120 min | 10.3 | 52.5 |

  Spec 049's test periods read a median of 19° on a different selection, its "no derived
  manoeuvre" periods of the test split.
- **Speed range over 120 min on quiet periods:** median 1.0 kn, 90th percentile 3.7 kn. That is
  material by the spec's line (a median over 1 kn), so speed wander is included.
- **By class**, the course-range median over 120 min is 7.3° for cargo, 7.3° for tanker, 10.8°
  for passenger, 12.7° for fishing and 24.3° for other vessels.
- **The spread is very wide**, about five to seven times between median and 90th percentile.
  The 2-minute course rate in quiet stretches ranges from below 0.1 °/min (31% of samples) to
  8–10 °/min. That top is the derived rule's threshold: 0.15 °/s, which is 9 °/min. The
  distribution falls smoothly with no gap between "wander" and "slow turns". Half of 60-minute
  windows never exceed 1.5 °/min, and a quarter exceed 4.6 °/min.
- **One vessel half is not like the other.** The vessels were split in two by a hash of the
  period key, and the halves agree at the median but not in the tail:

  | Statistic | Half 0 | Half 1 |
  |---|---|---|
  | 120-min range on quiet periods, median | 10.5° | 10.1° |
  | 120-min range on quiet periods, 90th percentile | 60.3° | 43.3° |

  So the tail is set by a few vessels. **The spec's SC-001 tolerance (20% on the 90th
  percentile) fails real against real**, and it was set without this check.

## Candidate processes

Each candidate was fitted on one half of the vessels and scored on the other, and the two folds
were summed. The score is a Gaussian likelihood of non-overlapping course increments at lags of
10 to 90 minutes. Shorter lags were left out because they carry the smoother's own course
noise: a fit that included 2 and 5 minutes put a 1–3 minute time constant in the rate.

"-mix" means each stretch has its own intensity, drawn log-normal and integrated out.

| Process | Held-out −log L | Parameters (fit on all) |
|---|---|---|
| Random walk in course (RW) | 860 | 3.3 °/√min |
| RW-mix | −23,681 | 1.6 °/√min, log sd 1.13 |
| Constant rate per stretch (CL) | 1,202 | rate sd 0.45 °/min |
| CL-mix | −21,647 | rate sd 0.37 °/min, log sd 1.23 |
| Mean-reverting course (OU) | 856 | sd 31°, T 167 min |
| **OU-mix** | **−23,715** | **sd 12.5°, T 110 min, log sd 1.13** |

- Letting the intensity vary between stretches is worth about 24,000 nats.
- Among the "-mix" fits, a random walk or mean-reverting course beats a constant rate per
  stretch (curved legs) by about 2,000 nats.
- An integrated-OU course rate, and the two-time-constant process (`OU2`), collapse to a random
  walk at these lags (rate time constant → 0). They were dropped.

### A rate model fitted by its quantiles

A piecewise-constant course rate (PCR) was also fitted: segments of exponential length, mean
D, with a log-normal rate magnitude. It was fitted by matching quantiles of the 2-minute rate
and the 60-minute range on half 0, then checked on half 1.

- The best fit is D = 30 min, a median rate of 0.15 °/min and a log sd of 1.6.
- Its held-out loss is 2.19 (summed squared log-ratio over 12 quantiles). CL-mix scores 1.94 and
  OU-mix 9.7 on the same statistic.
- It still understates the 2-minute rate tail (1.0 against 2.0 °/min at the 90th percentile) and
  overstates the 60-minute range (11.0° against 6.5° at the median).

### Simulated against real

Each candidate was simulated on straight 2-hour tracks at real speeds, then passed through the
derived rule.

- **No candidate reproduces quiet periods' 120-minute course range** within 20% at both the
  median and the 90th percentile. The best, OU-mix, gives 16.9° and 42.0° against 10.3° and
  52.5°.
- On the quiet-stretch 60-minute ranges OU-mix gives 12.5° and 33.5° against 7.1° and 48.2°.
- Wander alone makes the derived rule declare a manoeuvre in a quarter of OU-mix periods.

## What this changes in the spec (recorded before any registered result)

1. **The wander twin's source is empirical.** Each wander twin takes the course and speed
   deviations of a development quiet period, drawn by the twin's own stream:
   - course: c(t) − c(0);
   - speed: v(t) / v(0).

   No parametric process reproduces the spread. Resampling carries the real heterogeneity and
   the slow turns below the derived rule's threshold, which no candidate captured. It matches
   development by construction, so the check moves to the fresh real tracks, where it is
   reported. SC-001's 20% p90 line is replaced: the record states the wander twins' quiet
   ranges beside real fresh tracks and beside the half-to-half spread above.
2. **`ctl-w` marginalises wander instead of adding a rate per leg.** Wander is better described
   as a mean-reverting course with stretch-to-stretch intensity (OU-mix) than as curved legs
   (CL-mix), by 2,000 held-out nats. So `ctl-w` keeps `ctl`'s unknowns and replaces the bearing
   likelihood with one in which the target's course carries an OU process:
   - parameters: sd 12.5°, T 110 min (OU-mix);
   - intensity: a factor k chosen on development data;
   - mechanism: the bearings' covariance gains the lateral displacement that wander produces,
     seen at the line of sight.

   The intensity is not known per period, and that is the model's main approximation; the plan
   states how k is chosen. With k = 0, `ctl-w` is `ctl`.

## The bank: version 1 against version 2 (development, spent validation days)

Both versions were built by `scripts/research/wander_bank.py` and checked by
`scripts/research/wander_twin_check.py` (`twin-check-val.json`). The check uses spec 049's 97
validation periods (stride 12, spent seed 382). It compares the course range over 15-minute
windows inside quiet stretches of at least 15 minutes, on real targets, Annex B twins and wander
twins. Annex B legs are too short for 60-minute windows.

| Source | 10% | 25% | 50% | 75% | 90% |
|---|---|---|---|---|---|
| Real targets | 0.7° | 1.2° | 2.8° | 9.4° | 26.2° |
| Annex B twins | 0.0° | 0.0° | 0.0° | 0.0° | 0.0° |
| Wander twins, bank v1 (614 quiet periods) | 0.6° | 1.0° | 1.9° | 4.4° | 11.3° |
| Wander twins, bank v2 (1,090 periods, manoeuvres taken out) | 0.8° | 1.5° | 3.4° | 17.2° | 34.8° |

- Version 1 used only the periods with no derived manoeuvre, which are the calmest vessels.
- Version 2 uses every development period. Each derived manoeuvre is replaced by a straight line
  across its span, and its net change is removed from everything after it.
- Summed squared log-ratio to real over the five quantiles: v1 1.48, v2 0.54. **Version 2 is
  kept.**
- Version 2 overshoots the upper quartile (17.2° against 9.4°). The likely cause is the slow
  ramps either side of a derived span, which the rule misses and the flattening keeps; this has
  not been tested.
- Annex B twins carry no wander at all (every quantile 0.0°). That is what spec 049's twins
  lacked.
- Derived manoeuvres per period are 0.95 real, 4.01 Annex B twin and 4.2 wander twin.
