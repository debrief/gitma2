# Spec 040 E3: what the told-truth solve needs from a segmentation (seed 374, scored once)

**Questions.** H3: the estimate is very sensitive to knot timing and transition length. H4:
limits on speed and initial range improve the told-truth solve substantially. H5: undetectable
manoeuvres can be left out at little or no cost.

**Data.** The same 500 engagements as E1, clean and `all-central`; run `headroom/sl-e3-test`
(46207968727, commit f6d95509; costs files from E1 added in that commit, nothing else changed:
`scripts/research/sl_digests.py --check`). Tables by `scripts/research/sl_e3.py`:
[tables.md](tables.md). Every cell is system ÷ T0 per engagement in median absolute log range
error over the scored rows (above 1: T0 better); T0 is an oracle told the true times.

**Comparison written beforehand.** Stand-alone: +120 s gave 3.5; fixed two-minute length about
1.04; bounds 0.66 clean and 0.55 primary; detectable-only 1.0 clean and 0.8 primary.

**Result** (range; clean, then primary):

| Variant | clean | primary | median, clean | twice as bad, clean |
|---|---|---|---|---|
| shift −120 s | 1.495 [1.391, 1.611] | 1.203 | 1.41 | 0.33 |
| shift −60 s | 1.082 [1.027, 1.141] | 1.043 | 1.07 | 0.11 |
| shift +60 s | 1.081 [1.028, 1.140] | 1.035 | 1.04 | 0.12 |
| shift +120 s | 1.350 [1.255, 1.457] | 1.144 | 1.27 | 0.29 |
| shift +240 s | 2.328 [2.127, 2.537] | 1.549 | 2.17 | 0.53 |
| length 60 s | 0.924 [0.878, 0.970] | 0.943 | 0.97 | 0.05 |
| length 120 s | 0.965 [0.924, 1.008] | 0.983 | 1.00 | 0.04 |
| length 240 s | 1.245 [1.179, 1.318] | 1.131 | 1.14 | 0.19 |
| jitter 30 s | 1.031 [1.000, 1.067] | 1.044 | 1.01 | 0.04 |
| jitter 60 s | 1.089 [1.039, 1.141] | 1.048 | 1.03 | 0.11 |
| detectable only | 1.206 [1.151, 1.266] | 1.215 | 1.00 | 0.13 |
| limits, stiff | 1.326 [1.243, 1.415] | 1.188 | 1.00 | 0.16 |
| limits, soft | 1.042 [1.018, 1.068] | 0.998 | 1.00 | 0.03 |
| cut control | 1.169 [1.071, 1.282] | 1.329 | 1.18 | 0.27 |
| C″-robust | 1.712 [1.577, 1.869] | 1.975 | 1.45 | 0.38 |

**Rules.**
- H3: the larger of ±60 s is 1.082 [1.027, 1.141], wholly below 1.3: **timing to better than a
  minute is not the main requirement.** Forecast: the same. H3 is **revised**: a minute costs 8%,
  two minutes 35 to 50%, four minutes more than doubles the error; transition length does not
  matter up to two minutes (a shorter chord is slightly better than the true one: 0.92).
- H4: the better of the two penalties is the soft one, 1.042 [1.018, 1.068]: **the rule does
  not fire**; limits by penalty give no gain and the stiff form damages the solve. Forecast: no
  gain. H4 is **rejected for limits imposed this way**; nothing is said about another way.
- H5: T-det ÷ T0 = 1.206 [1.151, 1.266], wholly above 1.1: **T-det does not replace told-truth**.
  Forecast: undecided (wrong: the test is firmer than development's 1.135). H5 is **rejected**:
  leaving out changes under the threshold costs 21% as a tail (median 1.00, twice as bad in 13%).

**Beside.** The cut control is 1.17 × T0 clean and 1.33 primary; C″-robust 1.71 and 1.98;
C″-robust ÷ cut control 1.47 and 1.49. By thirds of the range bound the timing costs are larger
where the bound is tight (+240 s: 2.86 tight, 1.79 loose). In course and speed T0 is ahead of
the fine-tuned regressor (T0 ÷ regressor 0.79 and 0.71 clean).

**What it does not support.** Every ratio is against an oracle told true times; none is a bound.
A shifted structure moves every transition the same way, which a real detector's errors do not.
T-det's threshold is on a cost that is itself an oracle's. The limits result is this penalty in
this damped solve.
