# Plan: an uncertainty the time-late control can show (spec 046)

Draft, written while the owner chooses how step c continues (development record
`experiments/20261201-tlu-dev/`). It assumes the recommended option: register range and speed
now; course and history probability reported only. Nothing here binds until the decision record
is committed.

## What is fixed from development (spent seeds 340, 341)

- `ctl` unchanged (`carry.solve_ctl`); `run14` stores the declared history and up to ten
  candidates with their Laplace sds and evidences (`timelate/unc.py`, `run14.py`).
- Statement (`timelate/study14.py`): stated sd = √((a·Laplace sd)² + (b·candidates' spread)²)
  per quantity; (a, b) and the 90% factor fitted once on seed 340's record (fit run
  46721891368), all splits pooled; temperature 2.38 for the candidates' weights. The fitted
  values are copied into the decision record and never refitted.
- Course undetermined past a 90° half-width.

## Registered readings (fresh seeds: validation 380, test 381)

- Splits: Annex B (`man2`) and quiet decide; shifted prior, correlated, outliers and bias are
  reported only (SC-004).
- Criterion for range and speed: coverage of the stated 90% interval with a period-bootstrap
  95% interval wholly inside [0.85, 0.95] on Annex B, and on each third of the bound
  (cut points from the fit record); interval score below the constant-width control's.
- Reported beside each: median normalised squared error, coverage by declared history right
  or wrong, rows and periods.
- Course and history probability: reported only (development: course 0.80 on Annex B;
  probability not calibrated by split).
- Validation 380 checks soundness (the same readings, no decision); test 381 decides, scored
  once; panel review; write-up and slides.

## Risks

- Development coverage on Annex B is 0.880 [0.789, 0.955] for range: the interval's lower limit
  can fall below 0.85 at 48 periods. The test needs about 150 Annex B periods for a limit
  within ±0.05 (to be checked against the development bootstrap before registering).
- The "agreeing / disputed" slice is dropped: declared probability ≥ 0.9 held 3% of rows.
