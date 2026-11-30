# Spec 042, second development step (spent seeds 321 and 375): the stop rule fires again, by 0.02

**Question.** With an estimate of the size of the bearing errors added to what the gate reads
(the first step's review found the gate failing on an untold sd), does some setting bring the
false manoeuvres on quiet targets under half the hardened control's, within a 3% range cost on
every manoeuvring condition?

**Answer on development data: not quite.** Eight of 111 settings are within the cost line
(seven and the cut control). The best leaves a false manoeuvre on 0.168 of quiet targets under
the primary condition and 0.155 under the same mix without outliers. The hardened control's
rate is 0.301, so the line is 0.151. By the stop rule the fresh seed (376) is **not generated**.
The rule's output is "stop". The miss is 0.017, about ten engagements of 594; with the setting
fixed, a bootstrap of the statistic passes in 6.5% of resamples. By seed: 0.172 against a line
of 0.135 on seed 321, 0.165 against 0.167 on seed 375. This is the second design tuned on the
same two seeds and its figures have no forecast value.

**The stop is the 3% cost line's** (reviewer's finding; my line, written in the kickoff). With
the line at 4%, 5 of 30 settings pass the stop; at 5%, 18 of 61 do, the best at 0.079. The first
step's stop held at 5%; this one does not. And it is conditional on an estimate of the error's
size that is contaminated by geometry in a removable way (below). So this record does not show
that following fails; it shows that this estimate, at this cost line, is not enough.

Protocol: `configs/gc/protocol-2.json`, committed before any of its settings was evaluated.
Tables: [tables.md](tables.md) from [summary.json](summary.json) (`scripts/research/gc_eval.py
--protocol configs/gc/protocol-2.json`). Every system is read from one stored search per
estimate. Nothing here is a registered test: both seeds are spent, and this is the second design
on them.

## Data

The first step's paths (`../20261129-gc-dev/README.md`) and two more runs on seed 375 under an
untold sd alone (`sigma-central`: the true sd drawn log-uniformly between 1/1.5 and 1.5 times the
stated one): 300 manoeuvring (`sl/gc-dev-sig-man`, 46325973798) and 297 held-course engagements
(`sl/gc-dev-sig-held`, 46325973789). The error-size estimate was computed afterwards from
bearings regenerated for each run (`scripts/research/gc_scale.py`); the stored correlated share
recomputed from those bearings equals the record's on every row.

## The estimate

`follow.error_state`: on the edited bearings up to the row, the robust variance of second
differences over six stated variances. `scale` is its mean at lags of 80 to 120 s (about the
total error variance in stated units); `rise` is that over the level at lags of 10 and 20 s.

It reads the true sd where there is one to read (held course, by true ÷ stated sd; the three
engagements a seed with a target change left out, as recomputed by the reviewer):

| true ÷ stated sd | untold sd alone: scale, median | scale ≥ 1.7 | primary (seed 375): scale, median | scale ≥ 1.7 | stored share ≥ 0.2 |
|---|---|---|---|---|---|
| under 0.9 | 0.77 | 0.03 | 0.71 | 0.02 | 1.00 |
| 0.9 to 1.1 | 1.12 | 0.07 | 0.99 | 0.05 | 0.99 |
| 1.1 to 1.3 | 1.53 | 0.28 | 1.39 | 0.17 | 0.72 |
| over 1.3 | 2.12 | 0.90 | 1.91 | 0.72 | 0.09 |

The last column is the first step's fault in one line: where the true sd is over 1.3 times the
stated one, the correlation estimate reads "correlated" on 9% of moments in a mix that is half
correlated.

The scale's faults, measured by the reviewer:

- **Geometry, as claimed, and worse than I said.** The errors alone (true bearing subtracted)
  read a median of 1.01, with 5 to 6% of moments at 1.2 or more and none at 1.7. As used, on
  clean data a third of quiet moments and 42% of manoeuvring ones read 1.2 or more, and 7% and
  12% read 1.7 or more. It depends strongly on range: for manoeuvring targets under 5 km the
  median is 1.51 and 40% read 1.7 or more; beyond 20 km, 1.08 and 3%. So the flag fires on clean
  data at close range, where the solution is best determined. The contamination is the
  bearing's own curvature: deterministic, and removable by an estimate taken on residuals. No
  such estimate was tried; the whole grid and the stop are conditional on this one.
- **Under correlated error it reads about 0.88 of the variance** by construction, so a flag at
  1.7 needs a true sd about 1.32 times the stated one and cannot fire in the 1.1 to 1.3 band
  except by noise.
- Its error in sd is about ±12 to 14%, against bands 20% wide.

## What the selection rule returned

**Last look 3; gate 15, raised to 90 where the stored share is at least 0.2 or the scale is at
least 1.7.**

| Quiet targets given a false manoeuvre | cut control | hardened | first step's gate | this gate | this − hardened, paired |
|---|---|---|---|---|---|
| clean | 0.187 | 0.005 | 0.010 | 0.002 | −0.003 [−0.010, +0.003] |
| outliers | 0.214 | 0.030 | 0.042 | 0.027 | −0.003 [−0.013, +0.007] |
| correlated | 0.301 | 0.010 | 0.000 | 0.000 | −0.010 [−0.019, −0.003] |
| slow bias | 0.542 | 0.111 | 0.290 | 0.209 | **+0.098 [+0.051, +0.141]** |
| untold sd | 0.330 | 0.017 | 0.054 | 0.007 | −0.010 [−0.024, +0.003] |
| primary | 0.608 | 0.301 | 0.247 | 0.168 | −0.133 [−0.167, −0.103] |
| primary without outliers | 0.630 | 0.286 | 0.229 | 0.155 | −0.131 [−0.178, −0.088] |

| Range on manoeuvring targets, ÷ cut control | hardened | this gate |
|---|---|---|
| clean | 1.054 [1.033, 1.078] | 1.025 [1.011, 1.040] |
| outliers | 1.062 [1.030, 1.099] | 1.019 [1.001, 1.043] |
| correlated | 1.029 [0.991, 1.066] | 1.004 [0.978, 1.030] |
| slow bias | 1.024 [0.989, 1.059] | 1.024 [1.004, 1.049] |
| untold sd | 1.073 [1.031, 1.120] | 1.020 [0.998, 1.045] |
| primary | 1.055 [1.024, 1.087] | 1.022 [1.004, 1.044] |
| primary without outliers | 1.069 [1.022, 1.116] | 1.009 [0.979, 1.034] |

By seed, under the primary condition: 0.172 against the hardened control's 0.269 on seed 321,
0.165 against 0.333 on seed 375; clean cost 1.022 and 1.026. In course the cost is 0.99 to 1.04
(1.043 [1.018, 1.072] under an untold sd); in speed 1.00 to 1.02. The cost's median is 1.00 in
every condition; 1 to 3% of engagements are twice as bad.

Against the hardened control it is lower in false rate under both mixes on both seeds (paired
−0.097 on seed 321, −0.168 on 375), level elsewhere, cheaper by 2 to 6% in range (not separated
under correlation or slow bias), and **worse under slow bias alone by 10 points** (named
beforehand; forecast right). The comparison is not on equal terms: the hardened control's
setting was chosen on seed 321 alone, this gate is the best of 111 on both seeds. On quiet targets its estimates
are better than the hardened control's under the mixes (range error ÷ cut control 0.775 against
0.861 under the primary condition) and worse under slow bias (course 0.803 against 0.761).

## Where the remaining false manoeuvres are

Held course under the primary condition, both seeds, by true ÷ stated sd:

| true ÷ stated sd | engagements | scan, 95th percentile | cut control | hardened | this gate |
|---|---|---|---|---|---|
| under 0.9 | 194 | 52 | 0.304 | 0.021 | 0.010 |
| 0.9 to 1.1 | 167 | 58 | 0.467 | 0.066 | 0.012 |
| 1.1 to 1.3 | 143 | 83 | 0.944 | 0.573 | 0.378 |
| over 1.3 | 90 | 127 | 0.989 | 0.911 | 0.467 |

Where the stated sd is right or pessimistic, the gate leaves about 1%. Nearly all of what is
left is where the true sd is more than 1.1 times the stated one: 96 of the 100 false engagements.
There the scale flag at 1.7 fires on only 17 to 27% of moments in the 1.1 to 1.3 band, and a
threshold of 90 is under the null where the sd is over 1.3 times (127). A lower flag level
reaches them and is paid for on clean data:

| last look 3; gate 15 / 90 where share ≥ 0.2 or | false, primary | without outliers | slow bias | cost: clean | outliers | untold sd |
|---|---|---|---|---|---|---|
| scale ≥ 1.7 (selected) | 0.168 | 0.155 | 0.209 | 1.025 | 1.019 | 1.020 |
| scale ≥ 1.2 | 0.079 | 0.077 | 0.135 | 1.033 | 1.046 | 1.049 |

The second row is outside the 3% selection line. It would not be safely inside the decision
rule's 5% either: its clean-data interval is [1.016, 1.052]. It was not selected and is not a
result.

Of the gate's 255 false moments under the primary condition, 67% are on unflagged rows where
the true sd is over 1.1 times the stated one, and 21% are on scale-flagged rows where a
threshold of 90 is under the null. A flag that always fired, with gate 90 and last look 3, would
leave 0.066 (reviewer's figures).

No setting that divides the scan by the scale (families B and C) is within the 3% line. Within
5%, the best of them is as good as the second row above: last look 3 with gate 15 / 90 on the
scan over the scale, raised where the rise is at least 1.3, leaves 0.072 and 0.084 under the
mixes and 0.172 under slow bias, for 1.025 on clean data and 1.047 with outliers alone. Also not
selected and not a result.

## What this does and does not show

- The first step's review was right about the cause. An estimate of the error's size takes the
  gate from 0.25 to 0.17 under the primary condition at a slightly lower cost, and nearly
  removes false manoeuvres under an untold sd alone (0.007).
- It does not reach the line this spec set, and it does nothing for slow bias alone.
- **Would giving the search the estimated sd fix it? Not established, and my first draft of
  this record said more than the data do.** For it: the cut control's false rate tracks the true
  sd (under an untold sd alone, at 1.3 times and over, +0.40 [+0.25, +0.54] against the same
  engagements clean). Against it, all from the reviewer:
  - The cut control is also worse where the stated sd is too *large* (0.301 under 0.9 against
    0.179 at 0.9 to 1.1), where the correlation estimate reads "correlated" on 98% of moments
    and inflates the sd further.
  - In the mix above 1.3 the search has also lost its correlation correction (share under 0.2 on
    91% of moments). That is a factor of about 2.5 in sd, larger than the untold factor, and
    repairing it needs the joint estimate of scale and share that failed its synthetic check.
  - The best case is visible already: where the stated sd is right under the primary condition
    (0.9 to 1.1), the cut control still declares a false manoeuvre on 0.467 of quiet targets,
    the hardened control on 0.066 and this gate on 0.012. A search told its sd would still need
    the gate and the last look.
- Not a real-time candidate: about one quiet target in six under the primary condition and one
  in five under slow bias.

## Limits

- Development data, and the second design tuned on the same two seeds: the selected setting's
  figures are optimistic and have no forecast value. The stop rule's verdict is by 0.017 of a
  rate whose line is itself half of an estimate (0.301; 0.269 and 0.333 by seed).
- The stop rule ("half the hardened control's rate", within a 3% cost) is my line, written in
  the kickoff. **I first wrote here that the spec's decision rule would probably pass this
  setting on a fresh seed. That is not supported.** The gain clause would probably pass (−0.13
  on both mixes). The cost clause needs the interval wholly below 1.05: pooled over 800
  engagements the upper limits are 1.040 and 1.043, on seed 321 alone the primary cost is 1.032
  [1.006, 1.064], and taking the in-sample means as true the reviewer puts the chance that both
  intervals pass at about 0.23 with 300 engagements a condition, 0.42 with 500 and 0.65 with
  800. The likely outcome is "gain, cost not bounded". The ten worst engagements carry 76% and
  92% of the mean log cost.
- The decision rule still does not read slow bias alone, where the gate is worse than the
  hardened control. That is the same kind of defect the first review found in it.
- The stop line compares a two-seed rate (the hardened control's, primary) with a one-seed rate
  (the gate's, without outliers).
- Untold sd, slow bias, outliers, correlation and the no-outlier mix are one seed each.
- The scale estimate was first specified as a joint fit and replaced before any evaluation when
  it failed a synthetic check (`configs/gc/protocol-2.json`, `estimate_changed`). Long lags pick
  up the bearing's own curvature; its median on clean data is 1.11 to 1.15, not 1.
- One error family at central severities; one generator; a control built on it. The true sd is
  drawn once an engagement, so "the sd of this engagement" is estimable here; a sd that changes
  within an engagement was not tried.
- `error_state`'s unit test uses a straight-line bearing: nothing tests it on curved geometry.
  The reviewer checked it is causal (bearings after the row replaced by garbage: no change on
  664 rows).
- Not run: the reading by thirds of the range bound, the systems beside and the one-to-one
  matching (FR-011, FR-013, FR-015); they belonged to the quoted run.
- Nothing is carried: C″ stands.

## Reproducing

```bash
uv run python scripts/research/gc_scale.py <run dir> <packs> ...
uv run python scripts/research/gc_eval.py --protocol configs/gc/protocol-2.json \
  --man <hc-dev-man> <hc-post-man> <gc-dev-man> <gc-dev-cbs-man> <gc-dev-sig-man> \
  --held <hc-dev-held> <hc-post-held> <gc-dev-held> <gc-dev-cbs-held> <gc-dev-sig-held> \
  --man-pack 321=<pack> --held-pack 321=<pack> --out experiments/20261130-gc-dev2
```

`<packs>` holds `<condition>/train.f32pack` regenerated with `configs/gc/conditions.json` for
the run's seed and ranges.
