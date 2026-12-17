# Check C: is the AIS model's stated range spread calibrated? (development, spent seed 401)

Owner 2026-12-17, "Just C for now" (step C of the recommendations deck, PR 80). Development only:
nothing registered, nothing trained, nothing spent, no seed used. Seed 401's sealed test is
already scored and decided (`experiments/20261210-ais054-test/`); this reads it again.

**Question.** Spec 054's models state, at every token, a Gaussian in ln(range ÷ 10 km) and in the
two rotated velocity components (the variance head, trained by β-NLL). In range that is a
log-normal: lopsided in kilometres, with the longer tail at long range. Nobody had read those
spreads against the truth. Is it a usable "line of changing probability"?

**Method.** `scripts/research/ais054_calib.py` rebuilds each period of record
`results/timelate-ais054-test-48425174503` as `ais054_read.py` does (real targets and wander
twins from the sprint pool's test days, Annex B from the plan), runs the model on CPU (last
pass), and places the true ln range in the stated distribution at the record's rows (every
sixth row, bound determined). Course and speed are read by sampling the stated velocity
Gaussians. Tables by `scripts/research/ais054_calib_tables.py` (`tables.md`, `extra.json`);
readings in `summary.json`. Run in the session container (one CPU family), on the four models
of the sealed test: `ais-ctl-s1` (checkpoint sha256 968a963f…), `ais-big-s1` (d2347915…),
`ais-big-s2` (891f0179…), `ais-big-s3` (d8fd65f6…). The run used the scripts before two lint
changes (an unused variable removed, a line wrapped); no reading depends on them.

## Readings (range, 90% central interval)

| | Real AIS, 180 periods | Wander twins, 180 | Annex B, 182 |
|---|---|---|---|
| coverage at 90% | 0.875 to 0.892 | 0.922 to 0.937 | 0.887 to 0.902 |
| coverage at 50% | 0.51 to 0.52 | 0.55 to 0.56 | 0.53 to 0.56 |
| temperature (above 1: too narrow) | 0.96 to 0.99 | 0.86 to 0.87 | 0.87 to 0.94 |
| median 90% interval | × ÷ 1.05 | × ÷ 1.06 | × ÷ 1.14 to 1.17 |
| rank correlation of stated sd with error | 0.60 to 0.63 | 0.65 to 0.69 | 0.45 to 0.52 |
| periods with under half their rows inside | 4 to 7% | 1 to 3% | 7 to 10% |

- **Calibrated on average, and conditionally where it was checked.** Real AIS 90% coverage is
  0.86 to 0.92 in every third of the bound, on quiet and manoeuvring periods, and in every third
  of the model's own stated width (narrowest third 0.84 to 0.87, the weakest cell). Spec 037's
  regressor and spec 046's `ctl` statement failed exactly these conditional reads.
- **Sharp:** the stated width tracks the error (rank correlation about 0.6), so wide means wrong
  more often. A constant width fitted in sample scores far worse in log score (1.9 against 0.4
  on real).
- **Slightly too wide on the twins and Annex B** (temperature 0.86 to 0.94); on real, right.
- **Course and speed are too wide in the middle**: 50% intervals hold 0.57 to 0.67, 90% hold
  0.90 to 0.94. Errors are heavier-tailed than the stated Gaussians.
- **The error is balanced in ln range**: the truth lies beyond the estimate in 0.50 to 0.53 of
  rows, so a log-normal (symmetric in ln range) fits the centre; whether its tails are right
  past 90% is not read here.

## Limits

- One test seed, already spent; development reading, nothing registered. Bootstrap by period
  only; periods of one vessel and day are not independent, so the intervals are too narrow.
- Rows are correlated within a period: coverage per row is not coverage of a whole track. Between
  4 and 10% of periods have most of their rows outside the 90% interval (a whole-track miss).
- One hump only: a log-normal cannot show two competing histories.
- The model's track is not the reported estimate under the constitution; nothing here changes
  that. On Annex B the model's own track is worse than `ctl` in course and speed (spec 054).
- Truth on real tracks is smoothed AIS, not ground truth.
