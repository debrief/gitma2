# Spec 041, review 3 (claims and interpretation)

**Verdict: approve with findings.** The rule's output is reported correctly and the README is franker than most about (b). Figures marked *(recomputed)* are mine, from `hct-man/<cond>/errors.npz`, per-engagement median absolute error, geometric mean of paired ratios.

## Major

**1. "Hardened preferred" is the rule's output, but (b) could hardly fail and the setting sits on the line by construction.**
The selection rule (FR-003) picks the lowest false rate among settings *within* 5%, so the chosen setting is at the edge; (b) then asks only that the cost not be *wholly above* 5%, which at these interval widths needs a cost of about 8%. Three seeds, clean: 1.042, 1.052, 1.049; primary: 1.049, 1.023, 1.064 (forecast "1.02 to 1.05": wrong, and the point is above the line).
Accept: "By the registered rule: hardened preferred. The rule could not distinguish a 5% cost from a 9% one; the cost is about 5% on three seeds, separated from zero, and not shown to be under 5%."

**2. The cost is a tail, and the README's "4 to 5% twice as bad" covers it but not who pays.**
*(recomputed)* 77% of engagements are identical on clean data and 56% under primary. Among those that change, hardened ÷ unhardened is 1.23 clean and 1.15 primary; the 25 worst engagements carry more than the whole net log cost (25.6 of 24.0 clean; 30.5 of 30.1 primary). Trimmed 5% at both ends: 1.02 and 1.04. Clean data also costs 8% in course (1.083 [1.048, 1.119]), which the rule does not read.
Accept: "Three quarters of engagements are untouched; about one in 25 is twice as bad. The 5% is those engagements."

**3. The two halves of the trade are in different currencies on different populations.**
Held course is `held-course-ranges.json` (2–20 km, 40–120 min windows, no target changes); the cost is on MAN2. The benefit is a count of declarations; the cost is range error. Nothing in the record says what a false manoeuvre costs in range, course or speed on a held-course target, so "is the trade worth it" cannot be answered from it. **Cheapest next control:** score the held-course runs already made (`cut-ctl`, `cut-hard`, one leg, C″) for error against truth. No new solving.

**4. 0.32 is not a usable false-alarm rate, and the record should say so on its one page (SC-006).**
C″ on clean data is 0.003; `cut-hard` under primary is 0.320 [0.269, 0.374], with 0.42 declared spans a row. Every system fails here (C″ 0.949), so this is "least bad", not "candidate". The development gate at 115 reached 0.04 at 1.6% primary cost and was excluded only for 9% on clean data: the selection rule's accuracy line, not the evidence, kept the stronger measure out.
Accept: "Under the primary condition no system has a usable false-manoeuvre rate; the hardened control's is a third."

**5. "1.46 to 1.50 times better than C″-robust in range" needs its qualifiers.**
The systems differ in motion model, prior, search and editing; the ratio credits none of them. *(recomputed)* C with edited bearings ÷ `cut-hard` under primary is 1.20 in range: about half the log gap is editing (spec 039's finding, again left out of the headline; the table has 1.705 against 2.067). Classifying on each engagement's earlier rows and reading later ones, C″-robust ÷ `cut-hard` is 1.18 clean and 1.14 primary where C″-robust is within 1.25 of T0 (44% and 34% of engagements) and 1.87 and 1.77 elsewhere: it is C″'s failures repaired.
Accept: "…1.46 to 1.50 as a geometric mean (median 1.4; C″-robust better in a third); 1.2 against C with edited bearings under primary; 1.1 to 1.2 where C″'s segmentation holds."

**6. "The hardening gives up weak changes (74% → 86% of undetectable changes missed)" is not supported.**
`cut-ctl` "finds" 0.256 of undetectable changes on clean data against a chance rate of 0.29: nothing was being found. The move to 0.858 is fewer declarations making fewer chance matches. Detectable misses are 0.049 → 0.051. So the matching does not explain the 5% clean cost at all, and FR-013's joining table is absent.
Accept: "Undetectable changes were matched at the chance rate before and after. Detectable misses do not move on clean data; what the cost consists of is not established."

## Moderate

**7. Miss rates.** Between `cut-ctl` and `cut-hard` the chance rates are equal (0.29/0.28, 0.31/0.28), so their comparison stands. Against C″ under primary (chance 0.51) it does not: 0.233 missed is roughly 0.47 after a crude correction, against about 0.17. Drop cross-system miss comparisons under primary, or correct them.

**8. Warm start: "level" is too strong.** Three readings: 0.98 (seed 321, chained differently), 1.077 [1.013, 1.145] (374), 0.981 [0.937, 1.028] (375); the last two intervals barely touch. It declares the same history about half the time; 8% of engagements are twice as bad and 6–8% twice as good; on clean data it is *better* in speed (0.926 [0.880, 0.974]), unmentioned; under primary it declares more a row on held course (0.54 against 0.42).
Accept: "A different estimator whose mean difference changes sign between seeds; not characterised."

**9. The regressors were scored and are not reported.** *(recomputed)* `cut-hard` ÷ fine-tuned: range 1.15 clean, 1.51 primary (all three seeds); course 0.83 and 1.17; speed 0.69 and 1.08. The decision record lists them as scored beside; `rules.json` and the README omit them.

**10. Promised measures.** FR-002 names five; margin, quiet probability and a scan gate were gridded. Editing and effective sd were not switched alone (FR-004); the error-following threshold "was not tried"; seconds an estimate "were not measured in this run" (FR-020, story 3); share of scored moments (FR-010) is given as spans a row.

## Minor

**11.** `decomp.json` labels `cut-hard/cut-ctl` "better" with `share_twice_as_bad` 0.008: the labels read the other way round from the README's (correct) sentence. Say so in the record.

## Recommendation that follows

Not "adopt as a real-time candidate". "Preferred to the unhardened cut control; still ruled out by a one-in-three false-manoeuvre rate under bearing errors and 20 s an estimate." Next, in order: finding 3's re-score of existing runs; then the whole-history gate with a threshold that follows the estimated error (the 0.04 result is the only lead on the remaining fault), registered with a clean-data cost line.
