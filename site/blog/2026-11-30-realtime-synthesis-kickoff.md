---
title: "Kickoff: the real-time segmenter track as a whole"
date: 2026-11-30T12:00
tags: [kickoff, spec-043]
---

The owner closed the real-time segmenter track after spec 042 and asked for it to be written up
as a whole. This task gathers specs 039 to 042 into one account. Spec:
`specs/043-realtime-synthesis/`. Nothing is trained, nothing new is run, no seed is used.

<!-- truncate -->

## Where we are

- C″ is the standing real-time system; C is frozen.
- [Spec 039](/blog/2026/11/29/prior-informed-control) built the cut control: the time-late
  search run on the bearings so far and read at the last moment. It is better than C″ with the
  robust solve in range on every split scored, and not separated from the fine-tuned regressor on
  clean data.
- [Spec 040](/blog/2026/11/29/steady-leg-headroom) measured where C″'s gap to the solve told the
  true manoeuvre times lies: misses on clean data, false transitions under bearing errors.
- [Spec 041](/blog/2026/11/29/harden-cut-control) hardened the cut control's declaration: false
  manoeuvres on quiet targets halved under the primary errors, about 5% in range.
- [Spec 042](/blog/2026/11/30/following-gate) tried a gate that follows the estimated errors and
  stopped at development twice. Its reviews found that the remaining false manoeuvres sit where
  the true bearing sd is larger than the stated one.

## Where this task moves to

- One account: what stands and its faults, what each study decided and under which convention,
  what was withdrawn, what was never tested, and what would justify reopening.
- Every figure read from the committed records by one script; registered test figures, post-hoc
  figures and development figures kept apart.
- Two reviewers read the account against the records before it is published.
- Risk: a synthesis that pools figures from different seeds, systems or conventions into a
  headline none of the studies supports. Each figure carries its seed and its standing.

## How progress will be shown

- The systems against the solve told the true manoeuvre times, by seed, clean and under bearing
  errors.
- False manoeuvres on quiet targets by system and condition, registered and development figures
  marked apart.
- The withdrawn claims beside what replaced them.
