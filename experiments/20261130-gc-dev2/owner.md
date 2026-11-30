# Spec 042 for the owner: is the gated cut control a real-time candidate?

**No, and no fresh seed was used. Two development steps on spent seeds both stopped short of the
line I had set, the second by 0.02. Nothing here is a test result.**

## What was done

A gate on the cut control's declarations whose threshold rises where the row's own estimates say
the bearing errors are not white at the stated sd, and a last comparison with "no manoeuvre".
Every setting was read from stored searches on seeds 321 and 375. Three reviewers in two rounds;
every number reproduced.

## Where it got to

| Quiet targets given a false manoeuvre | hardened (spec 041) | step 1 gate | step 2 gate |
|---|---|---|---|
| clean | 0.5% | 1.0% | 0.2% |
| outliers | 3.0% | 4.2% | 2.7% |
| correlated | 1.0% | 0% | 0% |
| slow bias | 11% | 29% | 21% |
| untold sd | 1.7% | 5.4% | 0.7% |
| primary mix | 30% | 25% | 17% |
| primary without outliers | 29% | 23% | 16% |

The step 2 gate costs 0 to 3% in range on manoeuvring targets (hardened: 2 to 7%).

## What was learned

- Under the primary mix, false manoeuvres on quiet targets sit where the true bearing sd is
  larger than the stated one: the hardened control gives one on 91% of quiet targets where the
  true sd is over 1.3 times the stated one and on 2 to 7% where the stated sd is right. That is
  a property of every cut control so far, spec 041's included.
- An estimate of the error's size read from the bearings helps (25% to 17%) and is flawed: it
  picks up the bearing's own curvature, so it flags clean data at close range, where a blocked
  manoeuvre costs most. The fault is removable; I did not remove it.
- Slow bias alone is not helped by anything tried.
- The stop is my 3% cost line's. At 5% several settings reach 8%.

## Where I was wrong

- Step 1: I blamed the slow bias without testing it. It was the untold sd. A reviewer found it.
- Step 1 exploration: a flag on wild bearings looked like the answer (6% false). It fired on the
  mix's outliers; with those removed it left 52%. The stop rule caught that, where the spec's
  decision rule would not have.
- Step 2: I wrote that the gate would probably pass on a fresh seed, and that the search should
  be given the estimated sd. Neither was computed. The first is about one chance in four at the
  planned size; the second is untested, and where the stated sd is right the search alone still
  gives 47%.

## Recommendation (the owner's choice)

Nothing is carried; C″ stands.

- **A (recommended).** Two cheap checks on the spent seeds, then decide: the estimate taken on
  residuals (re-read from stored searches), and one search told the true sd and correlated share
  on held-course engagements, to size what "tell the search its errors" is worth. No fresh seed.
- **B.** Stop the real-time segmenter track and write specs 039 to 042 up as a whole.
- **C.** Overrule the stop rule and score the step 2 gate on fresh seed 376 against the hardened
  control. Forecast: gain shown, cost not bounded; still not a candidate.

Records: [README.md](README.md), [review.md](review.md), and the first step in
`../20261129-gc-dev/`.
