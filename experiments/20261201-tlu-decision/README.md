# Spec 046 decision record: an uncertainty the time-late control can show

Owner 2026-12-01 (decision card): "Register all, Annex B decides". Nothing trained; CPU only.

## What is bound

| Item | Value |
|---|---|
| Plan | `configs/timelate/tl-u.json`, SHA-256 `5eed3cbb971c855745703ca40fb92e0f6d0ce6c82328d049a1fc2801769873ae` (never edited) |
| Frozen statement | `configs/timelate/tl-u-statement.json`, SHA-256 `6e2772f95b55e40adc1832c0e873af4315f49a312e6a67d425f757334ac2a702` (the plan binds it; the scorer refuses another) |
| Code | commit `8b0a549b`; `search_code_sha256` `1146b9a9…` (the files `tlsolve.STATEMENT_FILES`: `ctl`'s and `unc.py`, `run14.py`), as in the development runs |
| Seeds | validation 380 (Annex B 96 periods, five other splits 48 each), test 381 (Annex B 400, others 96 each); claimed for spec 046 in `configs/seeds.json` |
| Runs | `configs/timelate/runs/tl-u-val.json`, `tl-u-test.json` |
| Registration | `registration.json` (`tma2-reglint`: 0 errors; warnings answered below) |

`ctl` is unchanged (`carry.solve_ctl`). The statement was fitted on development records of
spent seeds 340 and 341 (`experiments/20261201-tlu-dev/`), all six splits pooled (FR-004):
stated sd = √((a·Laplace sd)² + (b·candidates' spread)²) per quantity, (a, b) by interval score
then one factor to 90% coverage; candidate weights at temperature 2.38; course "undetermined"
past a 90° half-width; the declared history's probability σ(c0 + c1·logit p) with c0 0.138,
c1 1.164.

## The rule (Annex B, test seed 381, scored once)

Per quantity (range ratio, course, speed), the statement is **shown** when both hold:

- the period-bootstrap 95% interval of its 90% interval's coverage lies wholly inside
  [0.85, 0.95] (CR, CC, CS; course on determined rows);
- the paired per-period interval-score ratio, constant width ÷ statement, has its lower limit
  above 1 (IR, IC, IS).

The history probability is **shown** when right ÷ stated (means over periods) has its 95%
interval wholly inside [0.8, 1.25] (H).

Reported beside, deciding nothing: the same readings on quiet targets, the shifted prior,
correlated errors, outliers and bias (SC-004); by thirds of the range bound (frozen cut points
0.0227, 0.0537); by declared history right or wrong; the median normalised squared error;
course's undetermined share; failed periods; bins, slope and the read by true manoeuvre count
for the probability; the raw Laplace interval.

Validation 380 is a soundness check only (V1): the pipeline runs end to end and the Annex B
coverage is read; it decides nothing.

## Warnings answered

- **L7 (CR-lo, CC-lo; CS-lo just outside):** the development points (0.876, 0.880, 0.879 on
  Annex B, in-sample) are within the planned half-width of 0.85. The lower coverage clauses are a
  coin's toss at 400 periods. Kept as registered: the band is the spec's (0.85 to 0.95, set
  before any result), and the owner chose to register; the outcome is forecast as uncertain.
  The pooled fit over-covers quiet targets and under-covers Annex B, which is why Annex B sits
  near the lower line.
- **L12 (all forecasts):** written the day of the development run they come from; they are
  restatements, not predictions: lower coverage clauses a coin's toss; interval score and history
  probability expected to pass.
- **L8:** at 48 or 96 periods no coverage clause can pass (half-width about 0.08); at 400 they
  can, as the development points sit inside the band. "fires" records that, not a tuning pass.

## Known limits

- Shifted prior and quiet targets are outside what this statement can be right about: the
  history probability is 0.58 stated against 0.23 and 0.98 right on development data.
- Coverage is low where the declared history is wrong (0.76 against 0.94 where right).
- The statement is fitted on this generator's errors; the mismatch splits are reported only.
