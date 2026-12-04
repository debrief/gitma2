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

## Round 2 (owner 2026-12-01: work on course and probability first)

Scripts `scripts/research/tlu_r2_{c2,c3,p2}.py` → `r2_*.txt`; in-sample reading of the fit
seed in `insample/`.

- **Course is a seed-to-seed spread, not a mechanism.** Read on the fit seed itself, Annex B
  course covers 0.905 [0.844, 0.954]; on the check seed 0.803 [0.697, 0.893]. Neither
  distance to a declared or true manoeuvre, the stated sd, nor the target's speed separates the
  misses (0.78 to 0.91 across classes where the history is right). Factors by class (none /
  near / mid / far from a declared manoeuvre) leave check-seed course at 0.837. Half the misses
  on right histories are just outside the half-width (median error 4°, half-width 3.8°), a
  quarter are 36° and more (turn size or direction wrong with the times right).
- Consequence: 48 periods a split cannot fix a course factor; the fit should pool both spent
  seeds, and a registered test needs far more Annex B periods.
- **History probability is calibrated where the prior is right.** Recalibrated (logistic on
  the log-odds), the check seed reads stated / right: Annex B 0.65 / 0.65, bias 0.61 / 0.65,
  correlated 0.45 / 0.42, outliers 0.59 / 0.56. Where the prior is wrong it is not: quiet
  targets 0.58 / 0.98, shifted prior 0.58 / 0.23. Adding what `ctl` declares (quiet, manoeuvre
  count) moves quiet to 0.76 and shifted to 0.54: the declaration cannot tell a wrong prior.
  Logloss 0.605 → 0.600.
