# Spec 046 development: an uncertainty statement for `ctl` (spent seeds; not registered)

Runner `run14` (CI runs 46721891368 fit, seed 340 ordinals 48–95; 46721993540 check, seed 341
ordinals 144–191; six splits of 48 periods, commit 1c61c4b; results branches
`results/timelate-tl-u-fit-46721891368`, `results/timelate-tl-u-check-46721993540`). `ctl` is
unchanged. Fit on seed 340, all splits pooled (FR-004), read on seed 341:
`scripts/research/tlu_fit.py` → `fit.json`, `tables.md`; exploratory readings
`scripts/research/tlu_diag.py` → `diag.txt`.

Statement: stated sd = √((a·Laplace sd)² + (b·candidates' spread)²) per quantity, (a, b) by
interval score then one factor to 90% coverage on the fit seed; course "undetermined" past a
90° half-width; history probability from candidate evidences at one temperature (2.38).

Readings on the check seed (period-bootstrap 95% intervals in `tables.md`):

- Pooled 90% interval: range 0.902, speed 0.901, course 0.842 (19% of course rows undetermined).
  Annex B: range 0.880, course 0.803, speed 0.890. Quiet 0.93–0.97. Shifted prior 0.75–0.81.
- Median normalised squared error about 0.2 (0.45 for a calibrated Gaussian): too wide in the
  middle and too narrow in the tail.
- Where the declared history is right the interval covers (range 0.94 Annex B, 0.98 shifted);
  where it is wrong it does not (0.76, 0.77). The candidates' spread does not reach a truth
  outside the candidates. Course under-covers on Annex B even when right (0.84).
- History probability pooled: stated 0.54, right 0.58, slope 1.03. By split it is not
  calibrated: shifted stated 0.55 against 0.23 right, quiet 0.55 against 0.98.
- Factors by stated sd or by history probability do not lift course on Annex B (0.81–0.82).
- "Agreeing" (declared probability ≥ 0.9) holds 662 of 26,254 rows: the slice as defined is
  nearly empty.
