# Spec 049 panel, round 1: three approve with findings

Three reviewers (fidelity and reproduction; critical analysis; data and simulation realism) read the test record `experiments/20261205-real-test/` on 2026-12-05. Every figure reproduced. No bug changes a decided figure. The narrowed readings are in the record's README under "After the panel".

---

## Spec 049 test record: fidelity and reproduction review

**Verdict: approve with findings.** Every number in the test README reproduces from the raw arrays. I found no bug that changes a decided figure. The findings below narrow what R1 and R3 can claim, and record two procedural gaps.

## Reproduction (my own script, not `tma2.real.study`)

Script: `/tmp/claude-0/-home-claude/c7011b87-ce6c-5c2e-bd8e-06c41b228486/scratchpad/rev/repro.py`.

- **Periods.** 395 paired periods on 29 days. Ordinals 35, 73, 123, 357 and 395 are absent from both kinds, so 5 were left out. Real and twin have equal row counts in every period.
- **Registered readings.** R1 2.137 [1.824, 2.522], median 2.128. R2 1.169 [1.053, 1.311]. R3 1.163 [1.074, 1.251].
- **Beside.** Course and speed, shares, trims, thirds (2.22/1.41/3.10; 1.31/1.12/1.09; 1.10/1.09/1.31), S1 1.114 (real 13.99), median errors, IMM/EKF/one-leg ratios and R4 counts (152 of 446; 0.659, 2.38, 0.816; C″ 0.751, 1.81, 0.774; true 0.650, 1.80, 0.774; twin 0.149, 0.42) all match the README to its rounding. R4 is unchanged under a global nearest-pair matching.
- **Bootstrap seeds.** Lower limits are stable across bootstrap seeds 1, 2, 3, 49 and 100: R1 ≥ 1.81, R2 ≥ 1.050, R3 ≥ 1.077.
- **Columns.** The columns are correct. `row_errors` writes (relative range, course in degrees, speed in knots, position), and the scorer reads `[:, :3]`.

## Findings

1. **Major (interpretation): the twin is not matched in difficulty, and R1's decision rests on manoeuvring periods.**
   - Twins carry 2 to 6 Annex B manoeuvres each, 1,572 in all, and none is quiet. 234 of 395 real periods have no derived manoeuvre.
   - The real period's median range bound is 0.49× its twin's (IQR 0.29 to 0.78). Median true range is 18.5 km real against 14.8 km twin, with a ratio IQR of 1.00 to 1.47: the ownship steers on each target, so ranges differ.
   - One leg is 0.046× better on real periods, and C″ 0.47×.
   - R1 by kind of period:

     | real periods | R1 | interval |
     |---|---|---|
     | quiet | 1.32 | [1.11, 1.57] |
     | with a derived manoeuvre | 4.31 | [3.50, 5.31] |

     The quiet split would not pass the 1.5 line.
   - **Action:** "at matched geometry" (spec, US2) and "the only difference is how the target moves" should become "same start, ownship stream and noise draws". Report R1 by quiet and manoeuvring periods beside the pooled figure. The stop recommendation follows the rule, but it reflects `ctl` on real manoeuvres and drift, plus false declarations on quiet tracks (0.82 of quiet periods).

2. **Moderate: R3 is a tail.** The median is 1.00 overall, 1.003 on quiet and 1.000 on manoeuvring periods. The pooled 1.16 comes from the loose third (1.31) and from 19% of periods twice as good against 10% twice as bad. "Adopt the re-fitted prior" is the rule's output and should say that it changes the typical period by nothing.

3. **Moderate (procedural): the bound code digests are stale.**
   - Addendum 1 (be37ffb5) changed `src/tma2/real/study.py` (now `331ad637…`) and `src/tma2/real/split.py` (now `1622e0c8…`). The decision table still lists `d5670842…` and `a7af08c2…`, and the addendum records no new digests.
   - The change matches the addendum's text, and both files are unchanged from be37ffb5 through cf23864d and HEAD.
   - All other bound files (plan, run files, ranges, engage configs, manifest, `engage.py`) match their registered sha256 at cf23864d and HEAD.

4. **Minor: the test summary does not record the exclusion.** `summary.json` lists `left_out_over_max_derived: []` because the solve already dropped those periods; the 5 are inferred only from missing ordinals. I could not verify "at most 14": rebuilding the 400 tracks timed out locally. The addendum's claim that leaving them out "can only lower R1 and R2" is asserted, not shown, for R2.

5. **Minor: the bound on real periods is approximate and optimistic.**
   - It treats the derived table as constant-rate arcs and gives wander no freedom. That explains S1 real ≈ 14 and makes the real thirds partly a count of manoeuvres.
   - It is acceptable for banding. Every figure quoting a bound or efficiency on real periods should say so.
   - `tl-r-a.json`'s inherited `study.soundness_band` is [0.8, 1.3], while S1 uses [0.8, 1.6]. That field is unused by `real.study`, but it is confusing.

6. **Minor: the twin construction checks out.**
   - `_ownship` draws exactly two uniforms a leg whichever branch it takes, and both kinds have the same leg count. The cloned stream therefore keeps the leg lengths and the bearing-noise draws aligned.
   - The ownship headings differ through steering, as stated.
   - The stride takes 400 of the 407 stride-9 ordinals, so the last test day(s) are slightly under-sampled.
   - Days per period agree between my own stride walk and the scorer.

7. **Minor: the validation README** has a stray "C″ ÷ `ctl` (4.40)" with no real-period figure beside it.

---

## Spec 049 panel: critical review (what the results support)

**Verdict: approve with findings.** The three readings reproduce from the arrays (395 paired periods: R1 2.14, median 2.13; R2 1.17, median 1.05; R3 1.16, median 1.00). The registered rule's outputs stand as the rule's outputs. The record's wording goes further than the evidence on all three. My figures are per period, from `real-test.errors.npz`/`twin-test.errors.npz` with the scorer's pairing. Intervals marked "period boot" are not the registered day bootstrap. My scripts are in `scratchpad/rv/a.py` and `b.py`.

## Findings

1. **(Major) The twin is not a difficulty-matched comparator. R1 measures `ctl`'s model mismatch, not "real targets are harder".**
   - Every other system does *better* on the real periods than on the twins: C″ real ÷ twin 0.47, one leg 0.05 (median 0.13), EKF 0.19, IMM 0.77.
   - The real periods' range bound is half the twins' (paired 0.50). The twins carry 3.98 manoeuvres against 1.13, and the twins' ownship is steered on a different target, so true range differs too (real 1.2× farther).
   - In error ÷ bound, R1 is 4.3, not 2.1. Geometry therefore does not explain R1; it makes R1 larger.
   - What the reading shows: Annex B simulation flatters `ctl` against everything else. EKF ÷ `ctl` is 24 on the twins and 2.1 on real periods, IMM 18 against 6.4.
   - "The simulation does not stand in" follows for `ctl`'s accuracy and for system rankings. It does not follow for "real targets are harder to track".

2. **(Major) On real periods R1 is driven by `ctl`'s invented manoeuvres, an explanation the record does not give.**
   - Real periods with no derived manoeuvre (234): 1.32, median 1.56.
   - Split by `ctl`'s own declaration: where it declares nothing (43), real ÷ twin is **0.44** [0.28, 0.67]. Where it declares one or more (191), it is 1.69.
   - Where the real target manoeuvres, R1 rises with the derived count: 2.89 (one), 4.80 (two or three), 6.34 (four to ten).
   - So the factor of two sits where `ctl` fits arcs to wander or to real manoeuvres. It declares on 82% of quiet real periods, 2.4 false a period. This split conditions on the system's output, so it locates the effect and does not establish its cause.
   - The record does not separate wander, slow or small turns, and error in the derived truth (times about 40 s early, a 10° floor). It must not attribute R1 to any one of them.
   - The reference told the derived history is 6.4× worse on real periods than on twins (efficiency 14). No reading in this study can tell "unexpressible motion" from "wrong derived table".

3. **(Minor) R1's bound-third pattern is not monotone** (2.22, 1.41, 3.10). Report it as such; it supports no "where the bound is tight" story. Vessel class was not in the scored arrays and I could not recover it in time. The record should give R1 by class: development showed 0.58 to 2.01 manoeuvres per period by class.

4. **(Major) R2: a modest shift, not a typical lead.**
   - Median 1.05; `ctl` better in 55% of periods; 25% twice as good against 14% twice as bad.
   - Middle and loose thirds: medians 1.01, means 1.12 and 1.09. The lead is in the tight third (1.31, median 1.12).
   - Course: geometric mean 1.26, median 1.02. Speed: 1.10 [0.98, 1.24], not shown.
   - The result survives a two-sided trim (1.16 without the ten best and ten worst; 1.11 at 20%), so it is not a pure tail. The ten best periods still carry 47% of the summed log.
   - The lower limit 1.05 clears the line by 0.05, and validation's interval contained 1.
   - On twins the lead was about 6. Most of `ctl`'s lead over C″ does not survive real targets.

5. **(Major) R3: "adopt the prior" is not licensed as worded.**
   - Median 1.00; 15% of periods are tied within 1%; 10% are twice as bad.
   - The gain sits where the fitted prior declares fewer manoeuvres than `ctl` (191 periods: 1.34, median 1.24). Where both declare the same number (178), it is 1.01. Quiet periods in the loose third read 1.47.
   - So the gain is a reduced manoeuvre rate cutting false declarations on loose-bound periods, not a better description of real manoeuvres. Manoeuvring periods read 1.02 to 1.21 by third, medians about 1.00.
   - The comparison is also not prior-only. `true` is a single-prior search; `ctl` pools Annex B and the broadened prior. On the twins the same single-prior search under Annex B's own prior is 0.91 of `ctl`. "Adopt" would put a configuration nobody has scored (`ctl` with the fitted prior in its pool) into service.
   - The prior keeps Annex B's normal-leg form, which the prior note calls mis-shaped (real targets cluster their manoeuvres). It was fitted from tables made by a rule tuned on Annex B targets.
   - The forecast ("not shown") was wrong. The point moved from 1.13 (in sample) to 1.16 out of sample, which suggests the in-sample point carried little fitting bias.

6. **(Minor) Ways the design decides answers.**
   - R4's "false" counts are against tables with a 10° and 0.5 m/s floor, so some false declarations are real by construction.
   - Addendum 1 drops the busiest real periods. That biases R1 down, so it does not threaten the R1 verdict.
   - S1 checks only the twins. On real periods no soundness check exists for the derived truth itself; the FR-003 check simulated gaps and Gaussian noise only.

7. **(Minor) The registered lines were not coin tosses at the development points.** The power statement held. R2's margin was the thinnest, and the record should say so.

## Wording I would require

- **R1:** "On real tracks under a simulated ownship, `ctl`'s median range error is about twice its error on Annex B twins (2.14 [1.81, 2.51]), although every classical comparator does better on the real tracks and the real periods' bound is half the twins'. The excess is concentrated where `ctl` declares manoeuvres: on quiet real periods where it declares none, it is better than on the twins. Annex B simulation overstates `ctl`'s accuracy and its lead over the filters. The cause (wander, slow or small turns, or derived truth) is not separated."
- **R2:** "C″ ÷ `ctl` 1.17 [1.05, 1.31], median 1.05, mostly in the tight-bound third; course median 1.02, speed not shown. `ctl` stays standing by the rule; its lead over C″ falls from about 6 on simulation to a small average shift on real targets."
- **R3:** "By the rule, the fitted prior is preferred: 1.16 [1.08, 1.25], median 1.00. The gain comes from declaring fewer manoeuvres (1.34 where it declares fewer, 1.01 otherwise), mostly on quiet, loose-bound periods. Adopt it provisionally, as a manoeuvre-rate correction only. `ctl` with the fitted prior in its pool is unscored and needs its own check before it stands."

---

## Spec 049 panel review: data and simulation realism

**Verdict: approve with findings.** R1 and R2 stand as end-to-end readings: the pipeline adds nothing 1° bearings could see. The derived manoeuvre table cannot see slow or small turns, so everything that reads it is weaker than stated: R3's prior, R4, the real bound and its thirds, and the reference.

Evidence comes from scratch scripts, not committed. They use 120 test periods (stride 9, ordinals 0–119: early test days only), 150 development periods and `engage-test.json` engagements.

1. **(Major) The derivation misses slow and small turns.** Synthetic turns through the same pipeline (empirical AIS gaps, 10 m noise, λ 1e5, `segment.derive`):
   - Any turn at 0.05–0.12°/s: 0/15 found, even 45°.
   - 20–25° turns: 0/15 found at 0.3°/s, 3/10 at 1°/s.
   - 30° turns: 8/10 found.

   The smoother spreads a turn over about 5 minutes, so its peak rate falls below 0.15°/s. FR-003 tested only Annex B turns (30°–120°, at least 0.25°/s), just outside this blind region.

2. **(Major) "Quiet" real periods are not quiet.** 59 of the 120 periods have no derived manoeuvre. On those:
   - Course range over the period: median 19°, 90th percentile 57°.
   - Largest change within 10 minutes: median 11°, 90th percentile 34°.
   - Noiseless single constant-velocity bearing fit: χ² median 756, above 20 in 90% of them.
   - Pipeline null (a straight line at the same report times, through the same smoother): median 0.9, 90th percentile 3.5.

   Over 30-minute windows χ² stays small (median 0.28). The structure is real slow curvature, not artefact. Consequences:
   - R4's "false" manoeuvres (2.38 a period; 0.82 of periods with none derived) are not interpretable as false.
   - "A quarter as often, gentler" partly measures the detector. The fitted 0.16°/s turn-rate floor is the threshold's own.
   - R3 adopts a prior fitted to a censored table: a measurement, not "real statistics".

3. **(Moderate) The real bound is optimistic.** It assumes constant velocity between derived manoeuvres. Median bound on real periods is 0.004, against 0.008 on twins (per-period ratio 0.50). So real periods look easier than they are, and the "thirds of the bound" readings are mis-sorted. Label them as told the derived table.

4. **(Moderate) The twin's geometry differs.**
   - Real periods sit further out: median mean range 17.9 km against 14.4 km.
   - Maximum range exceeds 25 km in 66% of real periods against 35% of twins.
   - Twins are slower in the low tail: 10th-percentile speed 3.4 kn against 6.6 kn.
   - Twins carry about 4 manoeuvres against about 1.7 derived.

   Ownship turns are equal (3–4). Part of R1's 2.14 may be range: report R1 by range band.

5. **(Minor) Artefacts are negligible.**
   - Smoother residual on straight lines: about 9 m RMS.
   - Fixes more than 50 m off the smoothed track: 17% of periods, 1.3% of fixes. Only jumps above 40 kn are rejected.
   - On quiet periods the largest fix residual has a median of 9 m.

6. **(Minor) Selection.**
   - The rules (every report at 3 kn or more, gaps of at most 3 min, back-to-back 2-hour blocks) favour steady, well-covered coastal transits. They exclude slowing, loitering, harbour work and fishing hauls.
   - Classes are balanced per vessel, not per period: 30% cargo and 11% passenger in the sample. The spec's promised stratification was not delivered.
   - Addendum 1's 5 exclusions (1.2%) are immaterial.

7. **What to tell the owner.**
   - **What the study can say:** on 2025 US coastal AIS ground tracks (underway, well covered), `ctl` is about twice as bad as on Annex B twins and still beats C″. The leading cause is slow, persistent curvature that Annex B lacks.
   - **What it cannot say:**
     - Anything about the sensor: bearings are simulated, independent Gaussian at 1°.
     - Anything about association, which is certain.
     - Anything about tactical ownship behaviour: the ownship is steered on the true target.
     - Anything about other regions or years, or vessels below 3 kn.
     - True manoeuvre times. The derived table is blind below about 30° or about 0.12°/s.
   - **Next:** model slow course wander before fitting any further prior.

