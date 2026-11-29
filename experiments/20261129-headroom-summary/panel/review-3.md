# Spec 040, review 3 (claims and interpretation)

**Verdict: approve with findings.** The five outcomes in `rules.json` are what the registered rules return, and each README's limits section is honest. The owner's summary page is stronger than the records in six places; the recommendation rests on the weakest.

Figures below are recomputed from `rows-*.json.gz` and `runs/*/decomp.json`.

## Major

**1. "That is where the factor 1.7 to 2.0 … mostly sits" is not shown anywhere.** No record joins E1's misses to E3's errors. What the files do say points away from it:
- Clean, C″ misses a detectable change (120 s) in 149 of 500 engagements (30%), yet C″-robust ÷ T0 has median 1.45 and is twice as bad in 38%. 164 engagements have only undetectable misses, 187 none.
- `decomp.json` structure slice, clean: C″ ÷ T0 is 1.14 [0.98, 1.33] where C″'s structure is right at the first row (195) and 1.95 where wrong (305). "Wrong" includes undetectable misses and mistiming.
- Primary: 2.02 where right (60), 2.13 where wrong. The gap there does not depend on structure at the first row; C″ declares 3.0 false transitions a row on held course.
- Timing competes: of detectable changes C″ finds 76 / 82 / 87% at 60 / 120 / 240 s, so 29% of the "detectable misses" are found within 240 s, and +240 s alone costs 2.33.
- Dropping every undetectable change (T-det) costs 1.21, i.e. ln 1.206 / ln 1.712 = 35% of the clean gap; the other 65% is detectable misses, timing, false transitions and C″'s chord at its own knots, unseparated.

Testable, but not from the committed files (per-engagement ratios are not stored): join E1 rows to per-engagement C″ ÷ T0 by class (detectable miss; undetectable only; found late; none).
*Accept:* "C″ misses 18% of detectable changes (13% at 240 s) against the cut control's 7%. How much of the 1.7 to 2.0 this explains is not measured; at most 30% of clean engagements contain such a miss."

**2. Point 3 ("a detector that only declares what it can prove will sit at about 1.2 × told-truth at best") is contradicted by the record.** The cut control misses 68% of undetectable changes and sits at 1.17 [1.07, 1.28] in range, 1.03 in course, 0.99 in speed (T-det: 1.21, 1.16, 1.13), and 1.06 (not separated) where C″'s structure is wrong. T-det is a hard omission in a chord solve with true times elsewhere (spec 017's lesson: flattered and handicapped); it is no floor. Median 1.00, twice as bad in 13%: a tail.
*Accept:* "Hard omission of weak changes in this solve costs 21% on average, nothing in the typical engagement; the cut control omits most of them and is not worse."

**3. Point 4 contradicts the E2 rule's own output.** The rule returned "achievable at T* on every window": a threshold of 180 on edited bearings gives 1.0% [0, 2.3] false splits by goodness of fit alone. The summary says a stated rate "needs an error model, not a higher threshold alone"; no error model was tested. What "achievable" licenses is narrow: the first split's null on a one-leg fit at a threshold half of changes exceed by an oracle's cost. It says nothing about power, later splits, or short windows (T* is generous there, as registered). T* was forecast 245 and came 180.
*Accept:* "A higher threshold with editing gives a stated first-split rate at the price of about half the changes (oracle cost); whether an error model does better is untested."

## Moderate

**4. H1 "leaning yes" is not what the numbers lean to.** The point (0.627) is below the 2/3 line. U runs 0.43 / 0.63 / 0.71 at thresholds 10 / 25 / 50, 0.57 / 0.63 / 0.69 by tolerance, and 0.46 on the whole window. The claim holds for "at the scored row", not "undetectable". T-det's 1.21 neither contradicts nor supports H1: it shows undetectable is not harmless, which removes the consequence the owner attached to H1 ("fewer misses has no headroom").
*Accept:* "Undecided. Between two fifths and seven tenths of misses are under threshold, by convention; under half on the whole window."

**5. "Detectable" carries more than it can.** It is single-omission, others told, true times, threshold 25 against a null whose 95th percentile is 10. Spec 017 found it non-additive. The 18% against 7% compares systems that also differ in arc model, prior and search. "26% under mismatch" is at 115, not "over 25" as the sentence reads.

**6. H4 "Rejected" and "not worth pursuing: hard limits" overreach.** The rule did not fire. No hard limit was tested; the stiff penalty is a recorded implementation fault (development README), and the stand-alone 0.66 is unreplicated, not refuted.
*Accept:* "H4 not supported for a soft penalty (1.04 [1.02, 1.07]); limits imposed otherwise untested."

**7. H5 is rejected on this seed only.** Development gave 1.135 [1.075, 1.204], straddling 1.1. Two seeds, one fires. State both.

**8. Point 2.** Under the primary condition ±60 s is not separated from 1 (1.043 [0.996, 1.094]) and ±120 s is 1.14 to 1.20, not "35 to 50%". The costs are larger where the bound is tight (+60 s: 1.17 tight, 1.05 loose). Jitter of 60 s costs 1.09. C″'s own timing error is not measured.

## Minor

**9. Forecasts** are restatements from seed 321 (so labelled). Their only value is as a second seed: timing, length, limits and the scan percentiles repeat; T-det and T* do not.
**10.** `summary.json` labels `share_twice_as_bad` / `_good` the opposite way to `tables.md`.

## The recommendation

E4 (the joined-leg splitter) does not follow. Its three design aims rest on findings 1 to 3; the evidence favours the summary's own alternative, the cut control (0.71 of the clean log gap, 0.58 primary; level with T0 where C″ is wrong), whose open problem is held course (15% and 62% false).

Cheaper controls first, CPU, spent seed 374, same harness:
1. The join in finding 1.
2. Two oracles: T0 minus the detectable changes C″ missed, and C″'s segmentation with those changes added at true times. They measure what a perfect finder of detectable changes is worth.
3. C″'s transitions with true times substituted where matched, to isolate timing.

If (2) recovers under half the gap, E4's premise is gone.
