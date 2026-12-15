# ctl-x development read: protocol (written before any ctl-x result, 2026-12-09 ~00:45 UTC)

Development only, nothing registered, no fresh seed. Spent data: spec 049 validation days
(seed 382, `real-val`, stride 12, `configs/real/engage-val.json`), ordinals 0-39, and their
Annex B twins. Local CPU (session container), every system in this container.

Systems:
- `ctl` (carry.solve_ctl, unchanged).
- `ctl-x-3600`: course wander, cubic B-splines with knots every 3600 s, coefficient sd 0.1 rad,
  no speed wander, log det term in the evidence, posterior-mean read-out. Primary.
- `ctl-x-7200`: same with one cubic over the period (knots 7200 s). Secondary.
- Each ctl-x also reported without the posterior mean.
Knot spacing raised from the 1200 s first drafted after the design review's synthetic check
(20-min knots inflate the range sd 2-3x; >= 1 h about 1.25x). Chosen before any result.

Controls (as compute allows, same periods): `ctl` + the wander posterior-mean read-out on ctl's
own declared track; `ctl-x` without the log det term; `ctl-x` on noise-free real bearings.

Readings: paired per-period ratio ctl / ctl-x of the median relative range error (geometric
mean with period-bootstrap 95% interval, median, shares better / twice as good / twice as bad),
on real periods and on twins; declared manoeuvre counts. Ordinals 0-19 and 20-39 reported
separately as well as together (the first half may be used to pick between the two variants;
the second half is read for the pick).

What would make it worth registering: real gain with an interval wholly above 1 on 40 periods
and its median above 1, and the twin cost no worse than spec 052's ctl-w-k0.25-m (0.89 range).
