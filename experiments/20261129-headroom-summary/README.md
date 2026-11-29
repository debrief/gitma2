# Spec 040, steady-leg headroom: one page for the owner

Fresh seed 374, scored once; rules fixed beforehand (`../20261129-headroom-decision/`); outcomes
by `scripts/research/sl_rules.py` in [rules.json](rules.json). No detector built; C unchanged.

| | Hypothesis | Outcome | Figure |
|---|---|---|---|
| H1 | Most of C″'s missed changes are undetectable | **Undecided**, leaning yes | 0.627 [0.581, 0.670] of misses under 25; the line is 2/3 |
| H2 | 25 σ² is conservative on white noise, far too low under mismatch; a short window removes bias | **Confirmed** | 95th percentile 10 clean, 57 correlated, 113 primary; bias 60 → 8 at 12 min |
| H3 | Very sensitive to knot timing and transition length | **Revised** | ±60 s costs 1.08; ±120 s 1.35 to 1.50; +240 s 2.3; length free up to 2 min |
| H4 | Speed and range limits improve the told-truth solve | **Rejected** (as a penalty in this solve) | best 1.04; stiff form 1.33 |
| H5 | Undetectable changes can be left out at little cost | **Rejected** | 1.206 [1.151, 1.266], a tail |

What a better detector has to deliver, in order of what the numbers say:

1. **Find the detectable changes C″ misses.** C″ misses 18% of changes whose evidence is over 25
   at the scored row (26% under mismatch); the cut control misses 7% (8%). That is where the
   factor 1.7 to 2.0 between C″ and the told-truth solve mostly sits, and the cut control already
   takes about half of it (1.17 to 1.33 × told-truth).
2. **Place a transition within about a minute.** Inside a minute timing costs 8%; at two minutes
   35 to 50%. Transition length need not be estimated: any chord up to two minutes will do.
3. **Do not drop weak changes.** Leaving out everything under the threshold costs 21%: the
   weak changes matter to the solve even where no test can find them. A detector that only
   declares what it can prove will sit at about 1.2 × told-truth at best.
4. **A stated false-alarm rate needs an error model, not a higher threshold alone.** On held
   course C″ is clean on white noise and declares on 94% of engagements under the primary
   condition; the cut control 15% and 62%. Editing wild bearings and a window of 12 to 20
   minutes bring the scan's null most of the way back.

Not worth pursuing from this evidence: hard limits on speed and range inside the solve.

**Recommended next spec (E4, as agreed): the joined-leg splitter at scale**, built to (a) score
splits by evidence on edited bearings with a window-dependent threshold from E2's table, (b)
place knots to within a minute, (c) keep weak changes as hedged candidates rather than dropping
them; compared with C″, the cut control and T0 on the same rows, with false declarations on
held course reported. Alternatives: adopt the cut control's segmentation as the real-time
candidate and study its held-course false declarations first; or stop here.
