# Spec 041, reviewer 2 (method and code)

**Verdict: approve with findings.** I found no code fault that changes a reported number. The findings change what the numbers mean: "hardened preferred" is the output of a rule that could hardly return anything else, and the registered setting is probably not the best one in the grid.

## What checks out

- **Default path equals the cut control.** `hard.cut_path` (hard.py:70-99) matches `carry.solve_ctl`/`_search` with NaN C″ states line for line: same editing, effective sd, nominal starts, `evidence_search`, `candidate_set`, `pool`, `elimination_path` under the winning prior. `_declared` is `hedge.declared`.
- **Causal, no truth.** `_problem` slices `[:k+1]`; `scan.window` ends at `k`; the warm start is the previous row's declaration. Truth in `hcut.py` is written beside and never passed in.
- **Quiet term.** `_with_quiet` agrees with an independent mixture computation at q = 0.5, including at the prior's −690 clamp (my check).
- **Geometry.** The two ranges files differ only in `target_leg_length_s`, so held course is representative of the manoeuvring split.
- **Rule arithmetic.** `hc_rules.py` reproduces `rules.json`.

## Findings, by severity

1. **Major: part (b) puts the burden of proof on harm.** `hc_rules.py:33` passes when the lower limit is at most 1.05. With half-widths of about 0.03, a true cost up to about 8% passes. The test intervals are 1.049 [1.023, 1.079] and 1.064 [1.031, 1.099]: the cost is separated from zero, and non-inferiority at 5% (upper limit below 1.05) fails on both conditions. Report the outcome as "a cost above 5% is not shown", not "accuracy kept".

2. **Major: selection at the edge of the line guarantees regression.** `hc_eval.py:140-144` takes the lowest false rate among points at or below 1.05, so it picks the setting whose cost estimate is most favourably wrong. Dev 1.042/1.049 became 1.049/1.064 on test. Course on clean data is 1.083 [1.048, 1.119], which the rule does not read.

3. **Major: quiet 0.5 is not shown to earn its place, and the test cannot say.** On dev (`summary.json` grid):

   | Setting | Primary false rate | Range cost, primary | Range cost, clean |
   |---|---|---|---|
   | margin 5, quiet 0.01 | 0.310 | 1.011 | 1.014 |
   | margin 5, quiet 0.5 (registered) | 0.269 | 1.049 | 1.042 |

   Quiet 0.5 bought 12 engagements of 297 for three times the accuracy cost. The registered setting's test rate (0.320) equals margin 5 alone on dev. Margin 5 with quiet 0.01 was not scored on seed 375, so each measure's effect (FR-004) exists on one spent seed only. The README's "margin 5 with quiet 0.5 halves…" credits both; the dev README's "1 → 5 costs 1 to 1.5%" is the better description of the useful part.

4. **Major: three of FR-002's measures were not really tested.**
   - *Scan-null threshold:* fixed at 60 and 115, the primary-condition null, and applied to clean data, where the null's 95th percentile is 10. It was not scaled by the estimated error. Its 9% clean cost is that mismatch, yet it gave by far the lowest primary false rate (0.04).
   - *Short-window check of a declared manoeuvre:* implemented as a global scan of the last 12 or 20 minutes that vetoes every manoeuvre wherever it lies (hard.py:146-149). The "2.6 to 6 times worse" is by construction and says nothing about a local check at the declared span.
   - *Editing and effective sd:* never switched (research R1), so not "each one switchable".
   
   The record should say "only the margin and quiet probability were tested".

5. **Medium: what quiet 0.5 means.** It is a prior that the target never manoeuvres, independent of window length. That is knowledge of the evaluation design (a split that never manoeuvres), not Annex B; say so. Moving from (1, 0.01) to (5, 0.5) raises the last step's bar by about 8.6 nats and the other steps' by 4. The comparison is also only half coherent:
   - Search and pooling rank by plain evidence; the declaration ranks by the mixture.
   - The walk is greedy, so a path with two or more manoeuvres whose first removal costs at least the margin never consults the quiet history, however probable (confirmed on a toy path).
   - Under v3 beyond 5,868 s the no-manoeuvre history sits at the 1e-300 clamp, so the search must put a manoeuvre first.
   
   The residual 0.32 may be mostly multi-manoeuvre paths and long prefixes. Give false rates by declared count and prefix length (spec 015: 0.09 under 30 min, 1.00 over 90).

6. **Medium: the estimand.** "Any declared manoeuvre at any scored row" grows with the number of scored rows and ignores consequence.
   - FR-010's share of scored moments is not given: `hc_held.py:49` reports a mean count per row.
   - No error on held-course engagements (cut-hard ÷ cut-ctl, and ÷ one leg) is reported, so the cost of a false declaration is unknown.
   - Conditions reuse the same 297 engagements; "all but removes them under the other three" is not three samples.

7. **Medium: pairing across jobs.** `cut-ctl` (`cut_state`) and `cut-hard` (`cut_path`) run as separate matrix jobs (headroom.yml:81), possibly on different CPU families (spec 024's gotcha). They are two searches, not two read-outs of one path as on dev. This adds noise rather than bias, but it is in every paired figure, including (b). State the CPU models per job.

8. **Medium: tests against FR-032.**
   - The identity test uses one row of one fixture engagement and does not assert the path has more than one history, so the walk may not be exercised.
   - `test_quiet_matches_the_time_late_code` compares with the code it copies, not an independent computation, and omits q = 0.5.
   - `hc_match.match`, the chance rate, `hc_rules` and `hc_eval`'s selection have no tests.
   - The gate silently does not apply when the path lacks a no-manoeuvre history (hard.py:149); this is untested and uncounted.
   - The plan's stop condition (default equals the cut control on development data) has no record.

9. **Low: matching.** With a chance rate of 0.28 to 0.31, "detectable missed 4.9% → 5.1%" has little resolving power. The primary threshold of 115 mixes edited and unedited statistics (acknowledged). Reading at the last scored row mixes old and new changes; the by-time table is in `match.md` but not the README.

10. **Low: cost (story 3).** Seconds were not measured in the quoted run, and dev timings had four parallel workers on shared runners, so FR-020 is unmet. The warm start flipped between seeds (1.077, then 0.98); the dev figure was chained on another declaration.

## Missing controls

- Margin 5 with quiet 0.01 on seed 375.
- The whole-history gate with a threshold scaled by the estimated error.
- A local scan at the declared span.
- Held-course error ratios.
- False rate by prefix length and declared count.
- cut-ctl re-read from cut-hard's own paths.

## Alternative explanation to state

The gain is a higher evidence bar. Under the primary condition the Laplace evidence is miscalibrated by unmodelled correlation plus outliers; correlated or outlier error alone is almost fully fixed (0.03, 0.02) while both together leave 0.32. That points at the effective-sd estimate under combined errors, which this study did not touch.
