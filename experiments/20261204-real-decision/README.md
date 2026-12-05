# Spec 049 decision record: the time-late control on real AIS target tracks

Written 2026-12-04, before any validation or test result. A registered study, not a gate;
nothing trained. Registration: `registration.json` (`tma2-reglint`: no errors; three L12
warnings answered below).

## What is bound

| item | file | sha256 |
|---|---|---|
| plan | `configs/timelate/tl-r-a.json` | `eb3cde37265e295f7083e0b60e3222860fdf079eda9e8ee3b2547a6484a17254` |
| validation run | `configs/timelate/runs/r-a-val.json` | `56a75f5ec82712a268cc1b3bfdea46e6eb21c8fdb4c8fbbe43c79c7a9be34314` |
| test run | `configs/timelate/runs/r-a-test.json` | `c0a59a196d83ff28480e9766e385d315f694aa83f42feb0e596cff3e43e17f31` |
| re-fitted prior (development days only) | `configs/real/real-ranges.json` | `d3dd0ea02d07fe40f4711785d3bed08d8f94e9711a44c578509bfb5366f68621` |
| engagements, validation (seed 382) | `configs/real/engage-val.json` | `5a821cec5d81dfe7f1cdcb2fea599757fb22a76d533cea80e37b01833297ab59` |
| engagements, test (seed 383) | `configs/real/engage-test.json` | `73c28accc3e58fbc82fba4cd0a2404d7cbba2febe47ba63cb73fc0e779c2f839` |
| raw AIS subset | `real/ais/manifest.json` | `d81a4a636cca1ca599e176286affc49ab0e487fa6b63ab50c64f8eaad8491317` |
| scorer | `src/tma2/real/study.py` | `d5670842dc2680a7852b8f618a23ad96a399188770658c343fe0545a172eeda6` |
| engagements code | `src/tma2/real/engage.py` | `1aded09edcb0962b440867da4b7bda351333ad5bc09992359c86d66a14dd03f6` |
| periods code | `src/tma2/real/split.py` | `a7af08c2644eaf1289a3356f7619bbafaf4780c9d997f38c8654299a98059f7d` |

The solving code is the commit the runs record (`timelate.yml` writes it into every shard
header); none of these files is edited while a run reads them.

## Splits and sizes

Days and vessels are split by hash (`configs/real/selection.json`); development days fitted the
prior and set every choice here. Validation: 100 periods, every 12th of the 1,255 on 11
validation days, with their twins. Test: 400 periods, every 9th of the 3,663 on 29 test days.
Each real period gets a simulated ownship and bearings (seed per split) and an Annex B twin from
the same draws (`real/engage.py`).

## Systems

Scored on every period: `ctl` declared at margin 1, quiet probability 0.01 (`ctl-d1-q0.01`, the
standing system), C″ (`c2`), the search under the split's own prior (`true`: on real periods the
prior fitted to development tracks; on twins Annex B's), the reference told the period's
manoeuvre table (`ref-full`, and `ref-d10/20/40`), `search3`, one leg, the IMM and the EKF (runner
`run5`). Reported beside: the reference, `search3`, one leg, IMM, EKF.

## Estimands (units: periods, paired; intervals bootstrap over source days)

Each with the geometric mean and its interval, the median per-period ratio, the shares better,
twice as good and twice as bad, a 10% trim at both ends, range by thirds of the real period's
range bound, and course and speed beside.

- **R1** `ctl` real ÷ twin. Line 1.5, lower limit above it.
- **R2** C″ ÷ `ctl` on real periods. Line 1.0, lower limit above it.
- **R3** `ctl` ÷ the search under the re-fitted prior on real periods. Line 1.0, lower limit above
  it.
- **R4** (reading only): found, missed and false manoeuvres against the period's table (a
  declared span starting within 120 s of a true start, one to one), and on real periods with no
  derived manoeuvre the share where a system declares one.

## Soundness (validation; failure stops the study at validation)

**S1**: on the twins, the median over periods of the reference's per-period range efficiency,
median(|e| ÷ bound) ÷ 0.6745, within [0.8, 1.6]. Under its own model an efficient reference
reads 1.0. Tested against its fault: development run 1 had the bound without the manoeuvre
table, and the twins' told-history reference read 3.8 there (pooled; it would fail); after the
fix it reads 1.17 (development run 2).

Departure from the spec, recorded: the spec asked for the reference's efficiency on real
periods within a band. On development it is 14.8 (`ctl` is better than it): real tracks are
not legs joined by constant-rate arcs, so the reference is not a fit there and a band around 15
would test nothing. The real figure is reported beside, not checked.

## Decision logic (fixed now; `tma2.real.study.recommend`)

- R1: lower limit above 1.5: the simulation does not stand in for real targets; stop the
  identification line on Annex B simulation alone and judge further time-late design on
  real-track periods. Upper limit below 1.25: the simulation stands in; keep the line.
  Otherwise: between.
- R2: lower limit above 1: `ctl` stays the standing system on real targets; otherwise its lead
  over C″ is not shown on real targets.
- R3: lower limit above 1: adopt the prior fitted to real development tracks for real targets;
  otherwise keep Annex B's prior.

## Development readings (tuning, `experiments/20261204-real-dev-run2/`; 100 periods on 2 days)

R1 2.26 (median 2.48; sd of the per-period log 1.54); R2 1.51 (1.06); R3 1.13 (0.70), in sample:
the prior was fitted on the same days. At 400 periods the log half-widths are about 0.15, 0.10
and 0.07, so each line is decidable at the development point. Each clause fired on development
data: R1's and R2's on the whole split, R3's on the quiet periods (1.32 [1.11, 1.58]) though
not pooled ([0.99, 1.29] at 100 periods).

## Forecasts (restatements: written the day of their source run)

R1 above 1.5; R2 above 1; R3 not shown (the development point was in sample and its gain sat on
quiet periods). These are the development figures restated, not predictions.

## Order

Validation (seed 382) is run and S1 read; only if S1 passes is the test (seed 383) run, scored
once with `python -m tma2.real.study <run dir> --suffix test --out ...`, then a panel.

## Addendum 1 (2026-12-04, before any validation result was read)

The validation run (CI 47332402017) finished 19 of its 20 shards; shard `real-val` 7 (periods
70 to 79) was cancelled at the 350-minute job limit. Re-run one period a job (CI 47396637960,
`configs/timelate/runs/r-a-val-s7.json`), nine finished in 4 to 18 minutes; period 75 (a fishing
vessel with 17 derived manoeuvres) had not finished after more than four hours and was
cancelled. Nothing from either run was read except job times.

Changes, made before any reading:

1. A period whose derived table holds more manoeuvres than the search may declare
   (`max_manoeuvres` 10) is left out, real and twin together (`real.split.MAX_DERIVED`;
   `tma2.real.study` drops such periods where a run solved them). On the samples drawn: 3 of
   100 validation periods (11, 11, 17) and 5 of 400 test periods (at most 14). Leaving out the
   busiest real tracks can only lower R1 and R2 against what all periods would give; the count
   left out is reported.
2. Validation is scored from both runs' shards (`.github/workflows/tlmerge.yml`,
   `configs/timelate/merges/r-a-val.json`): the first run without shard 7, the re-run's nine
   periods; period 75's twin is unpaired and dropped.
3. The test runs in shards of five (`configs/timelate/runs/r-a-test2.json`, otherwise
   `r-a-test.json`), so one slow period cannot cancel ten. Shard size changes nothing a period
   computes in `run5` except C″'s padded chunks (AGENTS.md, spec 016), which is fixed before the
   test.

Digests after addendum 1 (recorded by the panel; unchanged from be37ffb5 through the test run's
commit cf23864d): `src/tma2/real/study.py` `331ad6370f39904ee7038f483b3cc6beb03bf29a60fd457759e6ae14d61f7236`,
`src/tma2/real/split.py` `1622e0c8ab0f95f1f84a57a2085f023d2aa5154edd987f2b8bf7fbbccb7f9301`.
