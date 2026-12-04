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

Range and speed fail by over-covering: upper limits 0.9529 and 0.9534, above 0.95 at every
bootstrap seed the panel tried (0.9515 to 0.9541). The forecast (a coin's toss at
the *lower* edge) was wrong in direction.

## Read beside (Annex B)

- Median normalised squared error 0.20 range, 0.10 course, 0.19 speed (0.45 for a calibrated
  Gaussian): the stated sd is too large for most rows and reaches 90% by covering a heavy tail.
- By thirds of the range bound: tight 0.959 / 0.949 / 0.961 (range / course / speed), middle
  0.952 / 0.932 / 0.950, loose 0.899 / 0.845 / 0.904. Coverage falls as the bound loosens.
- Declared history right: 0.969 / 0.944 / 0.961; wrong: 0.864 / 0.827 / 0.887.
- Interval score: median per-period ratio 1.87 / 1.55 / 1.59; twice as bad as the constant width
  in 5.5 to 7.5% of periods.
- History probability: stated 0.631, right 0.693; slope 1.00; "unsure" (under 0.5) in 30% of
  periods; bins 0.33→0.42, 0.50→0.56, 0.64→0.68, 0.78→0.86, 0.91→0.94 (stated→right). By true
  manoeuvre count: one manoeuvre stated 0.62 right 0.79; three or more stated 0.65 right 0.55.
- Annex B range coverage across seeds: 0.873 (340), 0.879 (341), both in-sample; 0.895 (380,
  96 periods); 0.935 (381). ~~Each seed's period-bootstrap interval is narrower than this
  spread.~~ [Corrected after the panel: the per-seed intervals are wider than the spread; only
  seed 381's interval lies above the other three points; the spread is consistent with the
  bootstrap, χ² ≈ 5.3 on 3 df.]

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

## After the panel (round 1, `review.md`: three approve with findings)

**Narrowed headline.** By the registered rule course is shown, on the 85% of rows it states
(0.776 counting undetermined rows as misses), and the history probability is shown; range and
speed are not, by 0.003. The record supports less than that:

- **The registered history criterion is looser than the spec's.** SC-003 asks for the observed −
  stated difference within ±0.05 and a slope interval containing 1. I registered right ÷ stated
  in [0.8, 1.25] (about ±0.15 here) without noting the change. On SC-003 the probability
  **fails**: +0.061 [0.021, 0.102], under-confident in every bin. It does not track what makes a
  history hard: stated 0.57 to 0.65 whatever the true manoeuvre count, right 0.79 for one
  manoeuvre and 0.55 for three or more. "Shown" stands only as the registered rule's output.
- **The statement's shape is wrong.** Median normalised squared error 0.20 / 0.10 / 0.19 against
  0.45; the nominal 50% interval covers 0.68 / 0.72 / 0.68 and the nominal 99% 0.977 / 0.942 /
  0.977. It is too wide on typical rows and short in the tail; 90% is reached by averaging.
- **The candidates' spread adds nothing shown.** Against the Laplace sd with one factor (fitted
  on the test rows, which favours the control), the statement is 1.03 / 0.99 / 0.915 in interval
  score: level in range and course, worse in speed. The 1.9× over a constant width is "an sd
  beats a constant".
- **Coverage depends on the bound and on the history.** Tight third 0.959 / 0.949 / 0.961, loose
  0.899 / 0.845 / 0.904 (NaN bounds, 3.3% of rows, fall into "loose"; without them 0.889 /
  0.838 / 0.900); declared history wrong 0.864 / 0.827 / 0.887.
- Annex B coverage is set by the mix of splits in the pooled fit (FR-004), not by Annex B.

**Nothing should be shown to an operator yet.** `ctl` is unchanged and stands; the statement is
not carried.

Corrections and additions: raw Laplace interval (registered as reported beside) on Annex B
0.754 / 0.719 / 0.752, median NSE 0.70 / 0.81 / 0.77; course undetermined by split 0.355
correlated, 0.273 shifted, 0.195 bias, 0.17 outliers, 0.12 quiet (`summary.json` holds intervals,
thirds and right/wrong for every split); forecasts: course's lower-edge coin's toss passed, and
the "pass" forecasts for the interval score (IR, IC, IS) and the history ratio (H) were right.
Not delivered from the spec: the agreeing / disputed and settled / unsettled slices, the share
beyond the 99th percentile as a registered reading, an all-periods reading with failures as
misses (none failed), tests of `history_rows`, `stated_p`, `rule14` and course near ±π.

Follow-on proposed by the panel (owner's choice): on spent seeds, a scale or quantile map
conditioned on the bound; scoring against a scaled Laplace sd and a per-third constant;
per-third coverage and median NSE registered as clauses; the history probability against SC-003
as written, with a manoeuvre-count term or a flag.
