# Spec 043 (synthesis of specs 039 to 042): review

Two reviewers read the first draft of `site/blog/2026-11-30-realtime-synthesis.md` against the
records. Both approved with findings. Full reviews: [panel/review-1.md](panel/review-1.md)
(fidelity) and [panel/review-2.md](panel/review-2.md) (critical).

## Fidelity (reviewer 1)

No figure invented; `tables.md` and `summary.json` regenerate exactly; two derived figures
recomputed. Findings taken in:

- Spec 042's stop was stated without the condition its reviewer attached (the 3% line, the
  estimate). Now stated with the 4% and 5% readings.
- H2 "holds" and H3 "revised" are the README's judgements, not rule outputs. Now labelled.
- The seed-375 C″-robust ÷ `cut-hard` figures were a quotient of two means; the paired figures
  with intervals (1.464, 1.496) are now read from the test run's `decomp.json`. Seed 373's derived
  ratios keep the approximation and say so.
- H4's corrected figure named its variant; both hard and soft limits now given.
- "13 to 22 seconds" was in no table and mixed two development timings; now said as such.
- Post-hoc figures (unchanged shares, quiet-target error ratios, the regressor comparison) now
  labelled; the regressor comparison now from the test run (scored beside).
- "Much of the primary gap is false transitions" was not measured; replaced by what was.
- The summary paragraph's lead over C″ dropped the seed dependence and the editing share; added.
- The deck put the regressor comparison under C; fixed.
- `tables.md`: statistic named correctly; "within the line" counts the cut control, now said.

## Critical (reviewer 2)

Findings taken in:

- "Driven by how far the true error exceeds the stated one" was development data written as a
  cause. Now "sits where", with the three facts the step-2 reviewer recorded against a simple
  sd story.
- "What stands" listed `cut-hard`'s gains without its faults. The faults are now listed beside
  them: regressor ahead on clean data too (1.14), the cost and its tail, the edge-of-line
  selection, quiet probability 0.5, the greedy walk, slow bias, the seed dependence and the
  editing share, the unmeasured cost per estimate, the generator family.
- The regressor comparison was given on one condition, without intervals and with the wrong
  standing. Now both conditions, test (beside), with the three figures for the primary condition
  explained.
- "Learning was not tested on this track" reframed spec 039's question; replaced by "nothing was
  trained; the question of prior or bearings is open".
- "This track's main failure is an untold sd" overstated; the reopening section now says what a
  measured error budget would and would not remove.
- H3 is now given under the primary errors too; the C″ bullet now separates systems, seeds and
  populations; the "never tested" list is completed and two items qualified; the untold sd's range
  is now 1/1.5 to 1.5; more of the panels' corrections are listed as withdrawn.

## Not changed

- Seed 373's ratios over T0 stay derived (no interval in the record); labelled.
- The quiet-target table by true sd stays: it is the track's most useful finding, and it is
  labelled development with its reviewer's caveats beside it.
