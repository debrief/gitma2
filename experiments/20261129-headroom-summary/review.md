# Spec 040: review panel, round 1

Three reviewers, each given the records and the code, not the conclusions:
[reproduction](panel/review-1.md), [method and code](panel/review-2.md),
[claims](panel/review-3.md). **Three approve with findings.** Every number in the records
reproduces; the bound files were unchanged between the decision record and the last quoted run
(only E3's costs files were added); the five rule outputs follow from the registered wording.

## Findings and what was done

| Finding | Reviewer | Action |
|---|---|---|
| The bounded layer's lower-limit Jacobian had the wrong sign: an iterate under a floor was pushed further under. T-bounds, T-bounds-soft and T-det-bounds are that fault; the decision record misdiagnosed it as stiffness; H4 untested | 2 | H4's outcome withdrawn in the E3 record and summary. Fixed after the run (be4ade73) with tests of both floors; corrected limits re-run on the spent seed, post hoc: 1.03 clean, 0.97 primary, no gain |
| "Where the factor 1.7 to 2.0 mostly sits" was shown nowhere | 1, 3 | Withdrawn; measured post hoc two ways (a join of misses to errors; the told-truth solve without C″'s misses): 0.54 to 0.58 of the clean log gap for detectable misses, 0.31 to 0.43 primary |
| "A detector that declares only what it can prove sits at 1.2 × told-truth at best" contradicted by the cut control | 2, 3 | Withdrawn |
| "A stated false-alarm rate needs an error model" contradicted by the E2 rule's own output | 3 | Withdrawn; replaced by what "achievable" licenses |
| H1 "leaning yes": the point is below the line; U is 0.43 to 0.71 by threshold and 0.54 once recent changes are set aside | 1, 2, 3 | Reworded "undecided"; recency table added |
| H3 quoted clean figures only; "larger where the bound is tight" holds for late shifts on clean data only | 1, 3 | Primary figures added; sentence narrowed |
| H5 fired on this seed only; T-det is a joint hard omission on single-omission costs | 2, 3 | Stated |
| E2 short windows are a subset; "achievable" has no power side; one window per engagement | 1, 2 | Stated |
| Threshold 115 is the edited scan's null against costs on unedited bearings; matching is not one to one and C″'s false transitions overlap by chance under mismatch | 2 | Stated as limits of the primary-condition E1 figures |
| "Confirmed" and "rejected" for H2 and H4 are judgements, not registered outcomes | 1 | Labelled |
| The recommendation (E4) does not follow | 3 | Changed: the cut control hardened on held course first |

## Not done

One-at-a-time omission of weak changes; U at the whole-window cost inside T-det; the scan's power
on short windows and its null as a running maximum; one-to-one matching with a chance-overlap
rate; C″'s transitions with true times substituted (timing isolated); C″'s segmentation with its
missed changes added (the other half of the oracle pair); failed solves counted in E1; unit tests
for the reading scripts. `summary.json`'s `share_twice_as_*` fields keep the reading script's
orientation. The decision README says "written 2026-11-28"; it was committed at 00:18 on the 29th.
