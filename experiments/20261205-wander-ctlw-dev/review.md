# Review of the stopped development record (spec 052)

One reviewer, fidelity and critical analysis, on the record, the write-up, the slides and the
code (`timelate/wander.py`, `run11.py`, `real/wander.py`, the reading scripts and the unit
tests). The reviewer edited nothing. For one check it ran the pure-NumPy parts of
`timelate/wander.py` on a synthetic problem.

## Fidelity

- Every figure in this record's README matches `summary.json`. The development README's tables
  look consistent too.
- (minor) The write-up gave "1,096 development periods" for the quiet-period wander figures,
  which come from the 614 quiet periods. Corrected.
- (minor) "Largest where the bound is tightest" holds for geometric means at every k. By
  medians at k = 1 on real tracks it is the reverse (tight 0.73, loose 0.50). Qualified.
- The comparator is the declared `ctl-d1-q0.01`. Named now.

## The stop rule

- Applied as written: no k is eligible. The real-track medians are 0.97, 0.61 and 0.37.
- (minor) The stride, the 3 periods left out and the shard size are departures from the plan.
  They are now listed as such.
- (minor) The time comparison is loose: `ctl-w`'s time also includes its edit and reference fit.
- (major, design) The Annex B clause was close to unattainable for any k above 0. Integrating
  out wander that is not there can only cost information. The plan promised a check that every
  clause can fire, and none was recorded. The clause decided the outcome by construction.

## Explanations and possible faults

- (major) `ctl-w`'s reported track is the arc fit alone, with no posterior mean of the wander
  added back. On real tracks and wander twins the truth carries the wander, so `ctl-w` cannot
  follow it, while `ctl` follows it with declared manoeuvres. That alone predicts a loss on
  wander twins that is larger in course than in range and grows with k. It undercuts "the loss
  is not only a wrong model of wander", which is withdrawn.
- (major) The leading wander mode's size does not show a loss of range information. On a
  synthetic two-hour problem with the bank's parameters at k = 0.5, the leading mode
  (singular value 155) lies wholly inside the span of the constant-velocity Jacobian: it is a
  constant course offset that the fit absorbs. Modes 2 to 4 lie 97%, 61% and 23% inside it.
  The range loss is real there: the end range's sd over range goes from 0.022 under white noise
  to 0.115 under Σ. So the explanation is plausible but its evidence was wrong. The right test
  is a bound with and without the wander covariance on the actual periods.
- (major) The covariance was not built for the wander twins. Σ uses the median intensity fitted
  on quiet stretches, while the twins carry bank v2, which is stronger and mixed (log sd 1.13).
  So the loss on wander twins is still compatible with a wrong wander model.
- (minor) Whitening shrinks the evidence differences between histories, but the margin and the
  quiet probability were tuned on white-noise evidence. Misses rise with k on Annex B twins.
  This is a second, unseparated mechanism.
- (minor) The effective-sd inflation (spec 016's estimate) may already absorb slow curvature,
  and Σ adds the same structure again. Untested.
- No coding bug was found:
  - the bearing map's signs and units match the nautical convention;
  - the 30-s integration is anchored at t = 0;
  - the whitener is checked against a dense solve;
  - log det Σ is per period, so it cancels between histories;
  - every residual on `ctl`'s search path is whitened.

## Asked for

- Withdraw "not only a wrong wander model", or qualify it. Done: withdrawn.
- Replace the singular-value evidence. Done: withdrawn, with the synthetic check stated. The
  bound on the periods themselves is not done.
- A `ctl-w` read-out with the wander's posterior mean, on spent data. Not done. It is the
  obvious untested variant: without it, "integrating wander out loses" is a statement about a
  read-out, not about the likelihood.
- State that the Annex B clause decided the outcome by construction. Done.
- Fix the 1,096/614 wording, and add the share of quiet periods declaring any manoeuvre (0.83
  to 0.64). Done.
