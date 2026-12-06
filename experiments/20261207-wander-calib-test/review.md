# Critical review of the calibration test record (one reviewer, 2026-12-06)

**Verdict: approve with findings.** The ratios were reproduced exactly from the test run's
shards (T1 0.973 [0.842, 1.138], T2 0.933 [0.773, 1.143], T3 1.005 [0.926, 1.083], T4 0.757
[0.637, 0.922]; 577 periods, 21 days). The outcome follows from the registered rule. Order was
checked: registration committed at fd834694 before any test job ran; no `src/` or scorer change
between registration and test; the split into two runs (256-job limit) and 600 → 580 periods per
run do not change which periods are scored; real and twin ordinals pair exactly.

Findings, all taken into the README:

1. Moderate: the README read two ratios the wrong way ("below 1 means the twin is easier";
   "the real period is better in 47%"). Below 1 means the twin is harder; 47% is the share
   where the real period is worse. Corrected.
2. Moderate: spread understated. For `ctl` 69% of periods differ by more than 2× (C″ 70%, EKF
   75%, IMM 30%), not "a third". Corrected.
3. Moderate: thirds of the bound cancel (`ctl` 0.85 [0.69, 1.04], 0.86 [0.68, 1.12], 1.26
   [0.99, 1.57]); the claim holds pooled, not within a third. Added.
4. Moderate: not stable across pools (1.16 development, 1.22 validation, 0.97 test). Per-day
   `ctl` 0.52 to 2.81; leave-one-day-out 0.94 to 1.00, so the test point is robust within the
   pool. Validation speed 1.56 [1.27, 1.73] carried as a caution. Added.
5. Minor: three periods (ordinals 33, 337, 530) were left out upstream by addendum 1's rule;
   "none was left out" was misleading. Corrected.
6. Minor: the EKF miss is material (point 0.76, median 0.70, course 0.65), not narrow.
   Corrected.
7. Minor: design selected on spent days; the record says so; the fresh pool was untouched.
- Scope: IMM and EKF count 576 periods (one period with no finite median). Stated.
- Minor: `dev-run2.json`, quoted in the decision README, was committed with the validation
  record rather than with the registration.

Code checked, no bug found: `real.split.periods` with `bank`/`twin_ranges` (pairing preserved;
the fitted plan differs only in `target_*` keys), `days_of(..., source="052")`, `bank_quiet`.
Not checked directly: the v3 bank's 2-hour course range (median 22°) against real quiet drift
(median 10°); the 15-minute ranges were matched, not 2-hour ones.
