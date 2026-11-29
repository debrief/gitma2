# Review panel, round 1: spec 039 test record

Three reviewers (fidelity, statistics, critical) read the decision record, the test record and
the per-row errors, each with their own code (`panel/`). **All three approve with findings.**
Every registered number reproduced to the third decimal; the 32 bound files hash identically at
the test's commit; the labels follow the registered lines; the cut control reads nothing after
the scored row and no truth. The findings narrow most of the first reading's prose, and the
README is corrected to them.

## Findings that change what may be said

1. **"Level with the regressor on clean bearings" is a cancellation (all three).** K1 clean is
   1.083 [0.987, 1.180], "not separated" by the rule, but the lower limit sits at 0.988 to 1.000
   over bootstrap seeds and counting unanswered rows as failures gives 1.10 [1.01, 1.21]. By
   thirds of the range bound it is 0.80 [0.68, 0.93] where tight and 1.39 [1.22, 1.59] where
   loose; twice as good in 24% of engagements and twice as bad in 20%. Against the solve told the
   true manoeuvre times the cut control is 1.09, 1.12, 1.10 in the three thirds: it behaves as a
   told-truth solve about 10% worse and reproduces none of the regressor's loose-bound
   advantage. On busier targets with clean bearings the regressor is 1.12 [1.05, 1.21] ahead.
   The far split's 0.95 is the regressor degrading, not the control improving.
2. **The spec's question is not answered (critical).** K2 "most" says the cut control repairs
   C″'s structure, which spec 037's panel already knew was the factor. It does not say the
   regressor's gain is prior knowledge. The regressor's efficiency below 1 where the bound is
   loose (1.01 clean, 0.62 primary; the cut control 1.28 and 1.00) remains the only evidence.
3. **"Better in course and speed" is speed, and in distribution only (statistics).** Course is
   0.80 as a mean but 0.98 as a median, better in 49% of engagements: a tail in the tight third.
   Speed is robust (median 0.70). On the shifted and far splits neither holds.
4. **K3 is a range result, and it is C″'s failures being repaired (statistics, fidelity,
   critical).** In range it is broad on all six (medians 1.13 to 1.32, better in 59 to 64%) and
   survives a 16-line multiplicity view. In course and speed it is level on busier targets under
   mismatch (1.01, 0.99). Classified on minutes 5 and 15 and read on minutes 10 and 20: where
   C″-robust is within 1.25 of the told-truth solve (35 to 46% of engagements) the cut control is
   1.14, 1.07, 0.95, **0.85 [0.75, 0.97]** (busier, mismatch), 1.02, 0.92; where C″-robust is
   over twice the oracle it is 1.5 to 1.9 and carries most of the gain. Clean and primary share
   engagements, so the six lines are three samples.
5. **Under mismatch about half of the gain is wild-bearing editing (statistics, critical).** C
   with edited bearings (scored, and missing from the first README) ÷ cut control, primary: in
   distribution 1.18 [1.08, 1.28], far 1.19, busier targets 1.05 [0.97, 1.14] (not separated,
   and the cut control worse in course, 0.87 [0.80, 0.95]). On clean data editing changes
   nothing, so the 1.26 to 1.42 stands there.
6. **K2 under mismatch is "a third to a half"** (0.47 by mean log, 0.36 by medians, 0.42
   trimmed); on clean data "most" by the rule, about two thirds for the typical engagement, in
   distribution only (0.32 on busier targets under mismatch).
7. **The cut control is not a neutral "classical system told the priors" (critical,
   fidelity).** It was built and tuned on this generator family over specs 013 to 018; its
   editing and effective-sd rules were designed for this error family; the busier-target split's
   statistics lie inside the broadened prior it pools, which was added in spec 016 because of
   that split. No split scored is outside its prior. It is also not `ctl-d1-q0.01` unchanged:
   the search started from C″'s track is not run, only the start from nothing.
8. **Nothing here licenses replacing C″ (critical).** No held-course split (the search's
   false-manoeuvre rate there was 0.08 after declaration on full periods; short prefixes are
   untested), rows 5 to 20 min after the zig only, 13 s an estimate not re-measured, 13% of
   engagements twice as bad, and three confounded differences.
9. **Q1 and Q2 test the read-out, not the prior hypothesis (fidelity, critical, statistics).**
   Q1's intervals ([−0.33, 0.39], [−0.26, 0.85]) contain both lines and zero: "between" is what
   any value returns. The read-out does move the solve (78 to 89% of rows change by more than
   10%), but it costs in the tight third with no prior at all (development: 0.83 to 0.86), and a
   correct posterior read-out cannot do that where the likelihood is tight. Leading candidate
   (fidelity's probe, not proven): the profiled cost is the whitened bearing χ² only, while the
   layer also minimises ridge and speed-continuity terms, so the mode is not the profile's
   minimum; a third of probed rows had the mode 0.1 to 2.8 units above the profile's minimum and
   some profiles were ragged. The tight-third cost is 0.79 clean (broad) and 0.89 primary (lost
   under multiplicity); none on far ranges. c2-prior harms on busier targets under mismatch
   (0.947 [0.905, 0.989]). The stand-alone note's claim (hard bounds on speed and initial range
   inside the solve) is neither contradicted nor tested.
10. **Efficiency (statistics).** The cut control's range efficiency is 2.0 to 2.6 in the tight
    third (told-truth 1.4 to 2.1): far from efficient where the bearings decide. In the loose
    third on the shifted split under mismatch every system is below 1 (cut 0.67, told-truth
    0.64, regressor 0.46): prior or a ceiling on relative error, not skill.

## Smaller findings (taken in)

- Forecasts marked "right" for K1, K2 and in-distribution K3 restate the development run of the
  same day. Genuine forecasts: K3 on the shifted and far splits (right), Q1 clean (wrong), and
  "the controls lose on the far split" (wrong: c2-prior 1.148 [1.091, 1.207] clean).
- Between-split statements are descriptive: three CPU families, different engagements. Paired
  ratios within one run are safe.
- The causality test perturbs bearings after one row of one clean engagement; causal by
  inspection of the slicing. No CI ran the unit tests at the test's commit (they pass locally on
  identical code). Four called files are not in `digests.json` (unchanged, by git).
- Not delivered and now listed: FR-004's tight-posterior test; fall-back and two-mode counts;
  the moves-the-solve share on test in the tables; Q2 pooled; seconds per estimate; declared
  against true manoeuvre counts; efficiency by thirds in the README.
- "Costs 11 to 21%" is a ratio of 0.79 to 0.89, that is 13 to 27% more error.

## What the panel says may be written

- A classical system built on this generator family and told its manoeuvre statistics has the
  same pooled range error as the regressor on clean in-distribution data, by winning where the
  bound is tight and losing where it is loose. It behaves as a told-truth solve about 10% worse.
- It is 1.2 to 1.4 times better than C″-robust in range on these rows, by repairing C″'s
  failures; where C″-robust is near the told-truth solve it is level or worse. Under mismatch
  about half of that is wild-bearing editing.
- Whether the regressor's gain is prior knowledge is still open. This read-out does not test a
  range and speed prior.
- No claim about replacing C″.

## Recommended order (the owner's choice)

1. On spent seed 373, CPU: three separating controls (the cut control's declared history handed
   to the chord layer with the robust solve; C″'s transitions refitted with the arc model; the
   cut search under a flat prior), held-course prefixes with the false-declaration rate, and
   declared against true manoeuvre counts.
2. Spec 040, changed in four ways: carry the cut control and C with edited bearings as systems
   in E1 to E3; put hard bounds on speed and initial range inside the told-truth solve by
   constraint, not through `profile.py`, read by bound third (now the live test of "prior"); add
   held-course rows for the cut control to E2; "the same prior for every system" must name the
   broadened prior.
3. Only then consider the cut control as a real-time candidate: registered, fresh seed, a split
   outside its prior, cost per estimate. No GPU.
