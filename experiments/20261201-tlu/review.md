# Spec 046 panel, round 1

Three reviewers (fidelity, critical, code), 2026-12-01; all approve with findings. Every decided number reproduces; no bug changes a decided number. My answers are in the test record's README ("After the panel").

## Fidelity reviewer: approve with findings

Every decided number reproduces from the arrays with independent code (5 bootstrap seeds × 4,000): Annex B coverage range 0.9353 [0.9155–0.9167, 0.9529–0.9536], course 0.9108 [0.889–0.890, 0.930–0.931], speed 0.9371 [0.9187–0.9195, 0.9531–0.9535]; interval-score ratios, history (1.097), bins, thirds, right/wrong and NSE all match; bindings (plan, statement, code digests) as registered; the rule's output follows the registration.

1. The cross-seed sentence is wrong: the per-seed intervals (340 [0.78, 0.95], 341 [0.78, 0.96], 380 [0.842, 0.941]) are wider than the spread, not narrower; what holds is that 381's own interval lies above the other three points; 340 and 341 are in-sample.
2. The raw Laplace interval (registered as reported beside) is missing: Annex B 0.754 / 0.719 / 0.752, median NSE 0.70 / 0.81 / 0.77.
3. Reported splits thinner than promised: no intervals, no interval-score ratios except correlated, no undetermined course share (0.355 correlated, 0.273 shifted, 0.195 bias).
4. Twice as bad is 5.5 to 7.5%, not 6 to 7%.
5. Forecasts only partly reported: course's coin toss passed; IR/IC/IS/H "pass" forecasts were right.
6. Print the margins to three decimals (0.9529, 0.9534) and say they are stable across bootstrap seeds.

## Critical reviewer: approve with findings

The rule's output is reproduced and stands as the outcome; what the record infers from it is wider than the evidence.

1. The history probability passes only a looser criterion than the spec set. SC-003 asks for the pooled observed − stated difference within ±0.05 (and a slope interval containing 1); the registered rule reads right ÷ stated in [0.8, 1.25] (about ±0.15 at 0.63), a change the decision record neither notes nor explains. On SC-003 it fails: +0.061 [0.021, 0.102], under-confident in all five bins. Slope 1.00 [0.79, 1.32]. Stated probability is flat (0.57–0.65) across true manoeuvre counts while the rate right falls from 0.79 to 0.55 (one manoeuvre +0.17 [0.12, 0.24]; three or more −0.09 [−0.18, −0.01]).
2. The interval-score clause tested against a weak control. Against the Laplace sd with one factor (fitted on the test rows): 1.03 [0.99, 1.08] / 0.99 [0.92, 1.06] / 0.915 [0.87, 0.97] (range / course / speed); bound × one factor 1.02 / 1.00 / 0.99; constant per third 1.14 / 1.23 / 1.08. The candidates' spread is 57% / 93% / 58% of the stated variance yet adds nothing over a scaled Laplace sd: the 1.9× is "an sd beats a constant".
3. Too wide on typical rows, short in the tail: median NSE 0.20 / 0.10 / 0.19 (0.45 nominal); the nominal 50% interval covers 0.68 / 0.72 / 0.68; the nominal 99% covers 0.977 / 0.942 / 0.977. Coverage in a band is not calibration.
4. Pooled coverage hides conditional failure: tight third 0.959 [0.926, 0.983] range, loose course 0.845 [0.798, 0.888]; declared history wrong (123 of 400 periods) 0.864 / 0.827 / 0.887. SC-001's per-slice reading was not registered as a clause.
5. "Course shown" holds on the 85% of rows the statement answers (26% undetermined in the loose third); counting undetermined as misses, 0.776. Withheld rows have a median course error of 16° (42% within 10°).
6. The cross-seed spread is consistent with the bootstrap (heterogeneity χ² ≈ 5.3 on 3 df, p ≈ 0.15); the record's sentence is wrong. Annex B coverage is set by the mix of splits in the pooled fit (FR-004).
7. "Not shown" for range and speed is the rule's verdict by 0.003; report it as that, not as evidence of over-width (finding 3 is that evidence).

Recommended headline: by the registered rule only course is shown, on the 85% of rows it determines, under-covering where the bound is loose; the history probability passes the registered ratio band but fails the spec's ±0.05 criterion and does not track manoeuvre count; no interval is calibrated in shape and the candidates' spread adds nothing over a scaled Laplace sd, so nothing should be shown to an operator yet. Follow-on (spent seeds first): a scale or quantile map conditioned on the bound; score against scaled-Laplace and per-third controls; register per-third coverage and median NSE as clauses; re-register the probability against SC-003 with a manoeuvre-count term or flag.

## Code reviewer: approve with findings

No bug changes a decided number; the rule's outputs reproduce from the stored arrays and do not depend on the bootstrap seed (upper limits 0.9515–0.9535 range, 0.9532–0.9541 speed over bootstrap seeds 0–5). Conventions agree (course atan2(vx, vy) both sides; slot 0 matches err_ctl within 3e-6 relative). ctl_parts declares the same history as solve_ctl (its stored tag reads "edit" where solve_ctl says "plain": cosmetic). rule14 matches the registration.

1. study14.py: np.digitize puts NaN bounds into the loose third (1,328 man2 rows, 3.3%); without them loose reads 0.889 / 0.838 / 0.900 (range / course / speed) instead of 0.899 / 0.845 / 0.889. Reported number.
2. Rows with a NaN Laplace sd or from failed periods are dropped, not counted as uncovered; the docstring promises an all-periods reading that does not exist. Latent (0 such rows on test).
3. Spread taken about the declared history with weights over candidates only; negligible on test (14 of 400 periods declare a pruned member, all match a candidate).
4. The course factor is fitted on rows determined before scaling; design only.
5. Slices the spec requires and the code does not produce: candidates agreeing/disputed, settled/unsettled, the share beyond the 99th percentile of the NSE's nominal distribution. Not delivered; list them.
6. No tests of course near ±π, of course/speed sds, history_rows, stated_p or rule14.
7. history_rows: "right" is cut-aware, candidate merging is not; cosmetic.
