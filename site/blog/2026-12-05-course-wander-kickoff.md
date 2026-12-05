---
title: "Kickoff: slow course wander, in the simulator and in the control"
date: 2026-12-05T18:00
tags: [kickoff, spec-052]
---

Real ships do not hold a course the way Annex B's targets do: they drift. The time-late control
`ctl` can only describe a drift as a chain of manoeuvres. This task asks whether that mismatch
is why `ctl` was about twice as bad on real tracks as on their simulated twins. It tests the
idea on both sides: it adds wander to the twins, and it gives `ctl` legs that may curve slowly.

<!-- truncate -->

## Where we are

- [Spec 049](/blog/2026/12/05/real-tracks) scored `ctl` on real AIS target tracks.
  - `ctl`'s error is 2.14 [1.81, 2.51] times its error on Annex B twins, while every other
    system did better on the real tracks.
  - The excess sits where `ctl` declares manoeuvres. It declares on 82% of "quiet" real
    periods.
  - Those periods drift a median 19° in course over two hours.
  - The cause was not separated: wander, slow turns and error in the derived table remain
    candidates.
- Standing: `ctl` for time-late work, and C″ for real time. Nothing learned is carried.
- The owner chose this follow-on on 2026-12-05.

## Where this task moves to

The spec is [`specs/052-course-wander/`](https://github.com/debrief/gitma2/tree/main/specs/052-course-wander).
It is a registered study, not a gate. Nothing is trained, and it runs on CPU only.

Plan:

1. **Characterise wander** on development tracks, between derived manoeuvres. Fit candidate
   processes and choose one by held-out likelihood.
2. **Add a wander twin.** It is the Annex B twin plus the fitted wander, drawn from its own
   stream, so the existing twins are unchanged.
3. **Build `ctl-w`.** It is `ctl` with one slow course rate per leg, under a prior fitted to
   real tracks. With that prior at zero it must equal `ctl`.
4. **Register and score** on fresh real tracks (days not yet fetched) and fresh seeds:
   - W1, `ctl` ÷ `ctl-w` on real tracks (gain);
   - W2, the same ratio on Annex B twins (harm);
   - W3, whether the wander twin stands in for real tracks;
   - W4 and W5 reported, with no line.
5. **Panel review**, then a write-up and slides.

Rule:

- `ctl-w` replaces `ctl` only with a gain on real tracks and no harm on Annex B targets.
- W3 decides whether later simulation studies score on wander twins.

Risks:

- Wander may not be the cause. W4 says how much it explains.
- Curvature trades against range.
- Wander fitted between derived manoeuvres is censored by the table's blind spots.
- Fresh days may differ in season.
- The run time may roughly double.

Stop if no wander process reproduces the real course-range distribution. Stop also if `ctl-w`
cannot equal `ctl` at a zero prior.

## How progress will be shown

The data come from spec 049's development tracks (development), then fresh NOAA 2025 days and
fresh seeds (validation and test). The slides post will carry:

- course over time on real quiet periods, Annex B twins and wander twins;
- course-range distributions, real against simulated;
- track plots of `ctl` and `ctl-w` on a real period where `ctl` chains false manoeuvres;
- W1 to W3 with intervals, by thirds of the bound and by manoeuvre count.
