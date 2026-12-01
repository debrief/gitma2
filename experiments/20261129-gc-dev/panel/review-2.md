# Spec 042 (following gate), development record: review 2 (method and inference)

Reviewed: `specs/042-following-gate/{spec,research}.md`, the kickoff, `src/tma2/headroom/follow.py`,
`configs/gc/{protocol,conditions}.json`, `scripts/research/gc_eval.py`,
`experiments/20261129-gc-dev/{README.md,tables.md,summary.json}`.
Own computations from the stored paths and from bearings regenerated for seeds 321 and 375
(scripts and pickles in `/tmp/claude-0/-home-user-gitma2/ff663f47-91bc-55ce-b843-745389e675e2/scratchpad/rev2/`:
`load.py`, `lib.py`, `a1.py` … `a8.py`, `est.py`). My re-implementation reproduces the record's
headline table to the third decimal (selected gate 0.010 / 0.042 / 0.000 / 0.290 / 0.247 / 0.229;
costs 1.029 … 1.021), and the share and edit counts recomputed from regenerated bearings equal
the stored ones on 20,312 of 20,312 rows. No repository file was changed.

## Verdict: approve with findings — the stop stands, the reason given for it does not

The stop rule fires on the registered grid, by a wide margin, and that part is sound. But the
record's causal account ("nothing sees the slow bias"; "telling the conditions apart is the
limit") is wrong for the two mixes that the stop rule reads. What the gate fails on there is the
**untold bearing sd** (`sigma_factor_max: 1.5` in both mixes), which no document of spec 042
mentions, which no condition isolates, and which a crude scale statistic largely repairs on both
seeds. Finding 1 is major: the "Why" section, the README's first paragraph, R2's last sentence
and the "what next" must be rewritten before this goes into a write-up or AGENTS.md.

## Findings

### 1. MAJOR. The residual false manoeuvres under the mixes are the untold σ, not the slow bias

Evidence (held course, seed 375, true σ ÷ told σ read from the regenerated mismatch truth;
log-uniform in [0.67, 1.5]):

| true σ ÷ told | n | rows flagged (share ≥ 0.2) | scan p50 / p95 | cut-ctl | hardened | selected gate | gate 115 |
|---|---|---|---|---|---|---|---|
| primary, < 0.9 | 93 | ~1.00 | 17 / 49 | 0.269 | 0.022 | 0.000 | 0.000 |
| primary, 0.9–1.1 | 78 | ~1.00 | 22 / 51 | 0.462 | 0.115 | 0.013 | 0.000 |
| primary, 1.1–1.3 | 78 | 0.56–0.89 | 36 / 86 | 0.962 | 0.590 | 0.385 | 0.038 |
| primary, 1.3–1.5 | 48 | 0.01–0.20 | 50 / 109 | 1.000 | 0.875 | 0.917 | 0.104 |
| primary without outliers, < 1.1 | 171 | 0.997 | 16–21 / 47–52 | 0.29–0.47 | 0.023 | 0.006 | 0.000 |
| primary without outliers, ≥ 1.3 | 48 | ~0.1 | 50 / 125 | 1.000 | 0.875 | 0.938 | 0.104 |

- Where the told sd is about right, the mix (which contains the slow bias) has the scan's null
  exactly where correlation alone has it (p95 51 against 51 for `corr-central`). The slow bias
  adds nothing visible inside the mix. The lift from 50 to 88 is the sd factor. Research R2's
  "what is left under the primary condition is the slow bias" was an untested attribution and is
  contradicted.
- 98% (454 of 465) of the selected gate's false moments under the primary condition, and 99%
  (222 of 225) without outliers, are on rows with share < 0.2. Those are not "noisy misses": 17%
  of mix rows have a share of exactly 0, and 18–19% of engagements are never flagged. The
  estimator (`timelate/corr.py::estimate`) fits second-difference variances in units of the
  *told* σ² with no free scale, so when the true sd is 1.3 times the told one it returns 0.
  On flagged rows the selected gate's false rate is 0.006 and 0.003 per moment.
- The same holds for the hardened control: 88 of its 99 false engagements under the primary
  condition (seed 375) have a true sd over 1.1 times the told one. Spec 041's "one quiet target
  in three" is largely an untold-σ result. That reframes 041 too and should be said.
- The edits flag "looked like the answer" in exploration not because it keyed on outliers as
  such, but because it covers the high-σ engagements the share flag drops (97% of primary rows
  have an edit).

A scale statistic already inside the estimator repairs most of it. Take `v` = the mean
second-difference variance at lags 80–120 s ÷ 6 (in told-σ² units), flag where share ≥ 0.2 **or**
v ≥ 1.3, gate 15 / 115, read on the stored paths (no new search):

| | seed 321 | seed 375 | pooled | hardened, pooled |
|---|---|---|---|---|
| false, primary | 0.081 | 0.047 | 0.064 (− hard: −0.237 [−0.274, −0.200]) | 0.301 |
| false, clean | 0.010 | 0.007 | 0.008 | 0.005 |
| cost, clean (range) | 1.025 [1.003, 1.048] | 1.040 [1.017, 1.065] | 1.034 [1.018, 1.051] | 1.054 |
| cost, primary (range) | 1.014 | 1.025 | 1.021 [1.001, 1.040] | 1.055 |

Seed 375 only (297 held, 300 manoeuvring): outliers 0.027, correlated 0.000, slow bias 0.215,
primary without outliers 0.054; costs 1.030, 1.021, 1.032, 1.011. Thresholds 1.2 / 1.5 / 1.8 give
0.040 / 0.091 / 0.165 under the primary condition, all well under the hardened control. With the
last look 3 and a low level of 25: 0.000, 0.007, 0.000, 0.064, 0.040, 0.040 for 1.052, 1.044,
1.021, 1.026, 1.016, 1.018 on seed 375, i.e. at or under the hardened control's false rate in
all six conditions at about its cost.

Caveats on my own numbers, so they are not over-read: post hoc by a reviewer, threshold picked
on these engagements (four values tried, all work), the statistic is contaminated by geometry
(23% of clean rows are ≥ 1.3; a proper scale estimate at short lags would do better), the path
searches themselves were run with the wrong sd, and the cost sits on the 3% selection line, not
under it (1.034 clean). It is a description of spent data. But it is enough to say the record's
conclusion "the two estimates the control has do not do it, and the missing thing is a slow-drift
estimator" is wrong for the mixes: the missing thing is an estimate of the sd, and it is cheap.

What remains true: under **slow bias alone** nothing flags (0.215–0.290 against the hardened
control's 0.111), and there the README's point 3 holds.

Required: (a) rewrite "Why" and the first paragraph; (b) add an untold-σ-only condition (and
σ + correlation without bias) to `configs/gc/conditions.json` before anything is concluded about
"which condition the gate cannot follow"; (c) "Not built" should list a scale estimate first.

### 2. MAJOR. "Stop at development" is rule-correct, but it forecloses a test the spec's own decision rule would probably have passed, and the record does not say so

- The stop is not a convenient exit as far as timing goes: the single-kind runs were launched at
  22:46 (f87cdbb1) and the protocol with the stop rule was committed at 22:52 (683af508); runs of
  that size cannot have been read in six minutes. The rule's margin is also wide (best 0.229–0.247
  against a line of 0.151; with the cost line at 1.05 the best is 0.224), so no bootstrap noise
  rescues it. Per seed: fires on 375; on 321 it cannot be evaluated as written (no cbs data).
- But the stop rule is much stricter than, and in a different currency from, FR-021. The setting
  "gate 15 / 115 where either flag" gives, under FR-021's own estimands, primary false 0.042
  against 0.301 (paired −0.259 [−0.295, −0.226]) and costs 1.030 [1.015, 1.046] clean and 1.026
  [1.006, 1.046] primary: both clauses met in-sample. It cross-validates: selected on seed 321
  it reads 0.037 on 375 (hard 0.333); selected on 375, 0.081 on 321 (hard 0.269). So seed 376
  would very likely have returned "gated preferred". The stop prevented a hollow pass (0.19–0.52
  without outliers, 13% cost with outliers alone), which is the right call — but the README
  should state plainly that the registered decision rule and the stop rule disagree, and that
  the decision rule as written in FR-021 was passable by a setting keyed on the primary
  condition's composition. That is a defect of FR-021 (it reads one mix), found before the
  seed was spent; say so.
- The "half the hardened control's rate" line has no stated reason. It is fine as a
  pre-commitment; it should not be described as showing the approach "cannot" work (finding 1).

### 3. MODERATE. The selected setting's advantage over the hardened control is thinner than the README's sentence

"It is cheaper than the hardened control and a little better under the two mixes":
- Per seed, primary: gate − hard is −0.027 [−0.061, +0.003] on seed 321 (not separated) and
  −0.081 [−0.121, −0.040] on 375. Half of the pooled gain is the hardened control being worse on
  375 (0.333 against 0.269); the gate is 0.242 and 0.253. The no-outlier mix is one seed.
- By moments the gain nearly vanishes: 0.200 against 0.209 (primary), 0.193 against 0.208
  (without outliers). It is in `tables.md`, not in the README (FR-010 asks for both).
- Held-course error, gate ÷ hardened, paired (not in the record in this form): primary range
  0.961 [0.930, 0.992], course 1.009, speed 0.986; slow bias range 1.042 [0.994, 1.097], course
  **1.111 [1.052, 1.179]**, speed **1.160 [1.094, 1.240]**. So under slow bias the selected gate
  is worse than the hardened control in error too, not only in the false rate (FR-012's "one
  currency").
- The cheaper cost is real and replicates: gate ÷ hard on manoeuvring targets 0.977 (321) and
  0.976 (375) clean; 0.964 and 0.975 primary; in course on clean data 0.951 pooled. The README
  under-states this: the hardened control costs 7.6% in course on clean data (1.091 on seed 375),
  the gate 2.4%.
- Under-stated as well: "last look 3; gate 25 / 115 where share ≥ 0.2" is at or below the
  hardened control's false rate on both seeds separately where two exist (primary −0.051
  [−0.084, −0.020] and −0.104 [−0.148, −0.067]; clean 0.000 both; outliers 0.024 / 0.013
  against 0.040 / 0.020) at equal or lower cost, and no worse in held-course error under slow
  bias (range 0.987, course 1.016, speed 1.034 [0.998, 1.079]). "A description of the grid" is
  the right status, but it is a two-seed description for four of the six conditions.

### 4. MODERATE. "A gate told the condition" is neither a ceiling nor quite what the text says

- "Every condition at 3% false or under for 4% or less": the primary condition at 115 is 0.034
  (0.040 on seed 321, which needs 150 for ≤ 0.03, at a cost of 1.031). Say "about 3%".
- Thresholds are picked in-sample from five values, but that flatters little: chosen on one seed
  and read on the other they give 0.010–0.040 false (clean 10–15, outliers 20, correlated 60–75,
  primary 115–150). Slow bias and the no-outlier mix are one seed and cannot be checked.
- It is not an upper reference. "The condition" is the wrong unit: inside the primary condition
  the threshold needed runs from 60 (σ ratio under 1.1: 0.02–0.05 false) to more than 115 (ratio
  over 1.3: 0.10 false at 115). A gate told the engagement's sd would beat a gate told the
  condition; the table hides the variable that matters (finding 1).
- "Where the errors are large a high threshold is cheap" is a ratio to a cut control that is
  itself much worse there; it is not evidence that the blocked manoeuvres do not matter. On the
  rows the raise blocks, the no-manoeuvre history is 2.7 times worse in range on clean data and
  1.38 times worse under the primary condition (worse in 81% and 62% of those rows).

### 5. MODERATE. Statements about the correlation estimate that are wrong or unsupported

- "It also fires on 22% of clean moments (the estimate is noisy on 5 to 20 minutes of
  bearings)". The estimate uses the whole history from row 0: median 52 minutes, range 23 to 94
  (rows 140–566 at 10 s). 5 to 20 minutes is the time since the zig. The flag rate hardly falls
  with length (0.30 at 25–42 min, 0.21 at 42–58, 0.19 at 58–75), so "noisy on short data" is not
  the explanation; a MAD-of-second-differences fit with a fixed scale and a 46 × 40 grid is.
- "No correlation at lags up to a minute": bearings here are at 10 s, so `LAGS` 1–12 are 10 to
  120 s (the code comment says 5 s). The estimator's grids were designed for another sampling.
- "Which is where most of the 3% clean cost comes from": supported. Gate 15 alone costs 1.003;
  the raise blocks a further 2.2% of clean manoeuvring rows, each 2.7 times worse; total 1.029.
- "It misses 22% of primary moments": true as a count, wrong as a description (finding 1).
- A continuous threshold in the stored share does not help, as one would now expect (misses have
  share 0): t = 15 + 100·min(1, share/s0) gives 0.20–0.24 under the mixes for s0 from 0.1 to
  0.6, at clean costs of 1.03–1.07; a cut-off of 0.02 gives 0.195 / 0.189 at 1.078. The README
  lists it as "not built"; it can be closed.

### 6. MINOR. What the README leaves out that the spec asked for

- Course and speed costs (in `tables.md` only). Selection read range alone; the selected setting
  is 1.031 [1.005, 1.063] in speed without outliers and 1.030 in course under slow bias.
- The cost is a tail, as the README says; sharper: the gate changes 6–16% of engagements,
  the both-ends 5% trimmed mean is 1.000–1.010 in every condition, and the ten worst engagements
  carry 65% (clean) to over 100% of the summed log cost.
- History length: false rates are flat over zig + 5 / 10 / 15 / 20 min, with a small rise at the
  last row under slow bias (0.155 → 0.221, selected) and for the hardened control under the
  mixes (0.20 → 0.24). Worth a line.
- FR-011's thirds of the range bound, FR-013 (systems beside) and FR-015 (matching) are absent
  from this record; fine for a stop at development, but say they were not run.
- The exploration behind R2 (three normalisations, with figures quoted to two digits) is from
  uncommitted scratch scripts. Either commit them or mark the figures as unreproducible. The
  "own median" result (98% of manoeuvring rows under threshold) is plausible; the "leaves the
  primary at 77, which is the slow bias" step is the one that was wrong.

### 7. MINOR. Wording

- README opening: "no, and the reason is specific" — the reason given is the wrong one. Suggested:
  "no setting of this grid; the gate fails on engagements whose bearing sd is larger than told,
  which neither flag sees, and under slow bias alone".
- "So the gate is not the limit. Telling the conditions apart from the bearings is" — too strong.
  Supported: "these two estimates do not tell them apart". A third, crude one largely does for
  the mixes.
- "Nothing sees the slow bias" — true for slow bias alone; it is not why the mixes fail.
- Kickoff, "Risks, known before the first run": lists the slow bias and the outliers, not the
  untold sd, though the primary condition has `sigma_factor_max` 1.5 and the scan and the share
  estimate are both in told-σ units. The two conditions added "to find out" could not find it.
- Limits: "The stop rule's verdict runs against that optimism, so it is the safer reading" is
  fair for the grid; it is not a safer reading of the mechanism.
- The implied next step (an estimator of slow drift) is the less promising one. Drift with a
  30-minute correlation time over a 25–95 minute history is confounded with a weak target change
  in a way that may be fundamental (a gate told the condition still pays 2–4% for it), and it
  matters only in the bias-alone condition. The scale estimate is the cheap lever and was not
  tried.

## What I would ask for before this is written up

1. Correct the causal account (finding 1) and state the FR-021 / stop-rule disagreement (finding 2).
2. Add σ-only and σ + correlation conditions; give the false rate of all three controls by true
   σ ÷ told σ in every table that has a mix.
3. One more development step on the spent seeds is justified by the evidence, not by hope: a
   proper scale estimate (free scale in `estimate`, or a short-lag robust variance), written into
   a protocol before reading, with slow bias alone named in advance as the condition it will not
   fix. Seed 376 stays unspent either way.
