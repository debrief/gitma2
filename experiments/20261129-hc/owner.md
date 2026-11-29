# Spec 041 for the owner: is the hardened cut control a real-time candidate?

**No. It is preferred to the unhardened cut control, and two things still rule it out.**

## What was done

The cut control (spec 039) declares manoeuvres too readily on targets that hold their course.
Its declaration was made stricter by two settings chosen on a spent seed with a rule written
first, checked on a second spent seed, then scored once on fresh seed 375. Nothing was trained.
Three reviewers approved with findings; every number reproduced.

## What it bought

| Quiet targets given a false manoeuvre | C″ | cut control | hardened |
|---|---|---|---|
| clean bearings | 0.3% | 18% | 0.3% |
| outliers only | 81% | 21% | 2% |
| correlated errors only | 78% | 31% | 3% |
| all error kinds (primary) | 95% | 62% | 32% |

On those quiet targets its estimates are better too: 13% in range and 31% in course under the
primary condition.

## What it cost

On manoeuvring targets, about 5% in range against the unhardened control (4.9% clean, 6.4%
primary; 8% in course on clean data). Three quarters of engagements are unchanged; one in 25 is
twice as bad. It stays well ahead of C″ with the robust solve (1.46 to 1.50 on this seed, 1.27
to 1.29 on the last), and behind the fine-tuned regressor in range (1.13 clean, 1.48 primary).

## What still rules it out

1. **One quiet target in three gets a false manoeuvre under bearing errors.** No system scored
   is usable there; this one is the least bad.
2. **About 20 seconds an estimate**, from development on shared runners; not measured in the
   quoted run. The cheaper warm-started variant is not characterised (its difference from the
   full search changed sign between seeds).

Also: the setting assumes half of targets never manoeuvre, which is true of this evaluation and
not of Annex B; and only two of the five measures the spec named were really tested.

## A pointer for what next (post hoc, this seed only)

Re-read over every setting on this now spent seed: a gate on the whole history at a threshold of
115 leaves 3% of quiet targets with a false manoeuvre under bearing errors for a 3% cost there,
but costs 13% on clean data, where that threshold is far too high. The margin, not the quiet
probability, does most of the registered setting's work. And on this seed the registered
setting sits just outside its own 5% line (1.06).

## Where my first record was wrong

- "Accuracy kept": the rule only showed that a cost above 5% is not proven. The cost is real.
- "Gives up weak changes": the unhardened control was not finding them either.
- The fine-tuned regressors and the error on quiet targets were left out.

## Recommendation (the owner's choice)

Nothing is carried; C″ stands. In the panel's order:

- **A (recommended).** One more classical step on the cut control: a gate whose threshold
  follows the estimated bearing-error condition, and a declaration that always considers "no
  manoeuvre". Registered with a clean-data cost the control must stay under. CPU only.
- **B.** The joined-leg splitter as its own spec (spec 040's E4).
- **C.** Stop the real-time segmenter track here and write it up as a whole.

Records: [README.md](README.md) (the quoted record), [review.md](review.md),
[supplement.md](supplement.md).
