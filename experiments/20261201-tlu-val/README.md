# Spec 046 validation (seed 380): soundness

CI run 46751686589 at commit 6e40997 (plan `configs/timelate/tl-u.json`, frozen statement bound
by digest); results branch `results/timelate-tl-u-val-46751686589` (arrays and period records).
Annex B 96 periods, five other splits 48 each. Decides nothing (V1).

The pipeline ran end to end; no period failed. Annex B coverage of the stated 90% interval:
range 0.895 [0.842, 0.941], course 0.878 [0.825, 0.925], speed 0.905 [0.855, 0.948]; history
probability right − stated −0.013. Reported: quiet over-covers (0.94 to 0.97; right − stated
+0.37), shifted prior under-covers (0.77 to 0.80; −0.32), bias 0.78 to 0.84 (−0.18), correlated
0.91 to 0.93, outliers 0.83 to 0.87. The rule's output at this size (not a decision) is in
`summary.json`. Soundness passed: the test on seed 381 was launched from the same commit
(run 46757514426).
