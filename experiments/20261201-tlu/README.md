# Spec 046 test record (seed 381, scored once)

CI run 46757514426 at commit 6e40997 (`ci.json`), plan `configs/timelate/tl-u.json`
(`5eed3cbb…`), frozen statement `configs/timelate/tl-u-statement.json` (`6e2772f9…`, checked by
the scorer), decision record `experiments/20261201-tlu-decision/`. Arrays and period records on
`results/timelate-tl-u-test-46757514426`. Annex B 400 periods; quiet, shifted prior,
correlated, outliers and bias 96 each. No period failed. `ctl` unchanged.

## The rule's output (Annex B)

| Quantity | Coverage of the stated 90% interval [95%] | In [0.85, 0.95] wholly | Constant ÷ statement, interval score [95%] | Shown |
|---|---|---|---|---|
| Range ratio | 0.935 [0.916, 0.953] | no (upper limit 0.953) | 1.91 [1.76, 2.08] | **no** |
| Course | 0.911 [0.891, 0.930] (15% of rows undetermined) | yes | 1.92 [1.73, 2.13] | **yes** |
| Speed | 0.937 [0.919, 0.953] | no (upper limit 0.953) | 1.75 [1.59, 1.92] | **no** |

History probability: right ÷ stated 1.097 [1.026, 1.160], inside [0.8, 1.25]: **shown**.

Range and speed fail by over-covering, by 0.003 at the upper limit. The forecast (a coin's toss at
the *lower* edge) was wrong in direction.

## Read beside (Annex B)

- Median normalised squared error 0.20 range, 0.10 course, 0.19 speed (0.45 for a calibrated
  Gaussian): the stated sd is too large for most rows and reaches 90% by covering a heavy tail.
- By thirds of the range bound: tight 0.959 / 0.949 / 0.961 (range / course / speed), middle
  0.952 / 0.932 / 0.950, loose 0.899 / 0.845 / 0.904. Coverage falls as the bound loosens.
- Declared history right: 0.969 / 0.944 / 0.961; wrong: 0.864 / 0.827 / 0.887.
- Interval score: median per-period ratio 1.87 / 1.55 / 1.59; twice as bad as the constant width
  in 6 to 7% of periods.
- History probability: stated 0.631, right 0.693; slope 1.00; "unsure" (under 0.5) in 30% of
  periods; bins 0.33→0.42, 0.50→0.56, 0.64→0.68, 0.78→0.86, 0.91→0.94 (stated→right). By true
  manoeuvre count: one manoeuvre stated 0.62 right 0.79; three or more stated 0.65 right 0.55.
- Annex B range coverage across seeds: 0.873 (340), 0.879 (341), 0.895 (380, 96 periods),
  0.935 (381). Each seed's period-bootstrap interval is narrower than this spread.

## Reported splits (decide nothing)

| Split | Range | Course | Speed | Right ÷ stated |
|---|---|---|---|---|
| Quiet targets | 0.979 | 0.968 | 0.981 | 1.91 [1.75, 2.08] |
| Shifted prior | 0.846 | 0.865 | 0.866 | 0.55 [0.40, 0.70] |
| Correlated errors | 0.958 | 0.919 | 0.970 | 0.88 [0.69, 1.06] |
| Outliers 2% | 0.925 | 0.911 | 0.948 | 1.05 [0.91, 1.17] |
| Slow bias | 0.888 | 0.878 | 0.889 | 0.99 [0.83, 1.14] |

Under correlated errors the intervals beat a constant width in course only (range 1.04
[0.89, 1.22], speed 1.05 [0.90, 1.24]).
