# Spec 041: review panel, round 1

Three reviewers, each given the records and the code, not the conclusions:
[reproduction](panel/review-1.md), [method and code](panel/review-2.md),
[claims](panel/review-3.md). **Three approve with findings.** Every number in the record
reproduces (rule (b) independently from the per-row errors, to 16 digits); the bound files are
unchanged; the rule was applied as registered and "hardened preferred" is its output; no code
fault changes a reported number.

## Findings and what was done

| Finding | Reviewer | Action |
|---|---|---|
| Part (b) puts the burden of proof on harm and would pass a cost up to about 8%; the setting was selected at the edge of the line, which guarantees regression; a test of "under 5%" fails on both conditions | 2, 3 | The record now reads "a cost above 5% is not shown" and gives the cost as about 5% on three seeds |
| The two halves of the trade were in different currencies; nothing said what a false manoeuvre costs | 2, 3 | Scored post hoc from the runs already made: on quiet targets the hardening gains 13% in range and 31% in course under the primary condition |
| 0.32 is not a usable false-alarm rate; "least bad", not "candidate" | 3 | Stated first under "what it does not" |
| Quiet 0.5 is not shown to earn its place (seed 321: margin 5 alone, 0.31 false at 1%); it encodes the evaluation's design | 2 | Stated; a post-hoc grid on the spent seed 375 was launched to score every setting there |
| Three of the spec's five measures were not really tested (fixed-threshold gate, a global "short-window" veto, editing and effective sd never switched) | 2, 3 | Stated |
| The fine-tuned regressors were scored and left out | 1, 3 | Added |
| "Gives up weak changes" unsupported: undetectable changes were matched at the chance rate before and after; detectable misses compared unpaired | 1, 3 | Withdrawn; the record says the matching does not explain the cost |
| The cost is a tail (76% and 56% of engagements unchanged; trimmed 1.02 and 1.04); course on clean data costs 8%; 10% in the tight third under primary | 1, 3 | Added |
| C″-robust ÷ hardened: the forecast (1.2 to 1.35) was wrong and the figure is seed-dependent (1.27, 1.29 on seed 374); half the lead under primary is editing; 1.1 to 1.2 where C″'s segmentation holds | 1, 3 | Added |
| Share of scored moments (FR-010) not given; false rate by history length and count | 2 | Added post hoc: two thirds of the hardened control's false moments carry two or more manoeuvres |
| Warm start "level" too strong; cost per estimate not measured (FR-020, FR-021) | 1, 2, 3 | Reworded "not characterised"; marked not delivered |
| `cut-ctl` and `cut-hard` are separate searches in separate jobs; CPU families differ between conditions | 1, 2 | Stated |
| Tests: the identity test may not exercise the walk; the quiet term is checked against the code it copies; matching, rule and selection scripts untested | 2 | Recorded, not repaired (the code is bound); see "not done" |

## Not done

Paired counts of detectable misses; a chance-corrected miss rate; a local scan at the declared
manoeuvre; a gate whose threshold follows the estimated error; editing and the effective sd
switched one at a time; seconds an estimate measured alone; unit tests for `hc_match`,
`hc_rules`, `hc_eval`'s selection and a multi-history path in the identity test; the plan's stop
condition (default equals the cut control on development data) recorded as a table.

## The panel's reading of what follows

Not "adopt as a real-time candidate": preferred to the unhardened cut control, still ruled out
by a one-in-three false-manoeuvre rate under bearing errors and about 20 s an estimate. The
remaining fault points at the evidence under combined errors (correlated or outlier errors alone
are almost fully handled; together they leave 0.32) and at the greedy walk. Next, in order: the
whole-history gate with a threshold that follows the estimated error, registered with a
clean-data cost line; a declaration that always considers "no manoeuvre".
