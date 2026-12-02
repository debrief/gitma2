# Spec 048 review

Two reviewers, 2026-12-02: fidelity and critical. Both approve with findings. Every figure in
`tables.md` regenerates byte for byte, and no decided number is wrong. All findings were taken
into the write-up and slides. The step (d) development record and AGENTS.md were corrected where
they shared an error.

## Fidelity reviewer: approve with findings

1. **Unsourced 3-to-1 ratio.** The misses-to-inventions ratio had no source. Now cited to note
   16 A, with both splits.
2. **Held-course false rate.** One slice was quoted (0.146). Now all three are given: 0.146,
   0.062 and 0.021, against spec 016's test 0.08.
3. **Medians.** "Median 1.00 for almost every comparison in (a) and (b)" was wrong for the bias
   and combined variants (0.72 to 0.91). Corrected in the post and on the slide.
4. **(a) reading.** The mechanism is now stated as untested. The speed harm with wild bearings is
   added. The repairs are counted correctly: five evidence repairs and a search start; the tail
   never fired.
5. **(b) Huber on clean data.** Now "leaned worse, not separated, enough to fail the harm screen".
6. **(b) bias mechanism.** Marked untested.
7. **Proposer check.** Added that the model's start was worse under the shifted prior (13 of 48).
8. **(c) history interval.** Both bootstraps are named, and the failure is stated on the point
   estimate.
9. **(c) omissions.** Added the panel's central caveats:
   - course coverage 0.776 when undetermined rows count as misses;
   - the loose third;
   - coverage where the declared history is wrong;
   - worse in speed against the scaled-Laplace control.
10. **"Always the largest turn".** Wrong. Now "±120° in half the periods"; the side figures are
    labelled by split.
11. **"Steering made it worse".** Over-generalised. Rewritten with Annex B, shifted and correlated
    read separately.
12. **The trade-off claim.** It was credited to (c), which leaves the declaration unchanged. Now
    (a) and note 16 B only.
13. **Margin 3.** It does not hold 5% with an untold sd (0.067; margin 4 gives 0.040, at 8 more
    misses). Corrected, with a table by error kind.
14. **The 0.187 line.** Source and condition given.

Also taken in from its omissions:

- `ctl`'s other known faults: bias, error-family knowledge, and correlated errors calling
  one-manoeuvre targets quiet;
- spec 017's 2.27 and 1.43;
- note 16 A's busier-target excess;
- SC-002's failure;
- "in the named quantity".

## Critical reviewer: approve with findings

1. **"Picked lead-lag's side in 5%" is wrong.** That figure counted identical legs (same side and
   60°). The sides agree in 0.52 to 0.67 of periods, as chance would give.
   - The synthesis column now reads the side-agreement share.
   - The post and slide are corrected.
   - The development record carries a dated correction.
   - "Turns the wrong way" is restricted to Annex B.
2. **"Beat no control on any split" holds only at the leg's end.** Over the leg, hold ÷ advice is
   1.39 [1.002, 1.96] on the shifted split and 1.41 [1.04, 2.02] on the correlated split.
   - Both measures are now in `tables.md` and the post.
   - The post says neither measure was registered.
3. **Design limits.** Four are now stated in the post and the record:
   - the decision falls after the whole history (decision-row error 0.02 to 0.03 for every
     policy);
   - the leg's bearings are white noise on every split;
   - three splits are one set of engagements;
   - candidates are carried at constant velocity.
4. **A mechanical cause.** C″ vetoes only at the first ownship turn (`points.fixed_points`
   uses `turns[0]`, confirmed), so an advised turn gets no veto. This is named in the post as an
   untested candidate beside ghosts, with note 16 A's busier-target figure. "C″'s veto at every
   turn" is added to never tested.
5. **The headline overreached.** Rewritten:
   - search is not the limit (best supported);
   - the likelihoods and the advice show no gain at their size (reach about 1.3 to 1.5), and
     were tried only on the error family `ctl`'s patches address;
   - the reporting changes what is said, not the accuracy;
   - the ownship-turn observation is marked observational and not reconciled with step (d).
6. **Wording of nulls.** Each null now carries its condition and the size it could have seen:
   "not shown"; Huber leaning; the model alone leaning worse under correlated errors; (a)'s
   mechanism untested.
7. **(c) summary.** Added:
   - held course right − stated +0.45;
   - correlated interval score 1.04 [0.89, 1.22];
   - undetermined course 27 to 36% off Annex B;
   - 0.776;
   - both bootstraps.
8. **Margin 3.** Presented as a candidate, not a free fix:
   - its accuracy cost was never measured;
   - clean data at 150 quiet periods cannot separate 0.073 from 0.040;
   - the untold sd needs margin 4;
   - register it wholly below the line in both false rate and range error, read by error kind.
9. **Smaller points.** 0.187 printed exactly; the design limits moved into the post; shared
   engagements stated under "How to read".

Not done: re-running the advice study with the limits removed (a roll-out advisor, C″'s veto at
every turn, the split's errors on the leg). These are listed as never tested. Doing them is the
owner's choice, not this synthesis's.
