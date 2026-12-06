# 17. A new machine-learning experiment: a network that refines its own track against the bearing geometry

Research spike, 3 December 2026. Nothing was trained and no money was spent. Every figure
below is read from a committed record, named beside it.

## The proposal in one paragraph

Train a whole-period (time-late) model that does not answer in one pass. It proposes a track,
is shown how that track disagrees with the measured bearings and with ship-like motion,
corrects it, and repeats three or four times, trained end to end on simulated periods. The
aim is the one thing no learned model here has done: be as precise as least squares where
the geometry fixes the answer, while keeping the advantage learned models already show where
it does not. A $6 first stage can kill the idea; the whole experiment is about $25 of the
monthly $50.

## What the record says about the earlier attempts

"No success" is close to right, with one qualification.

| Attempt | What was learned | Outcome | Why |
| --- | --- | --- | --- |
| Gate 1 (003) | Heads feeding a least-squares layer | Passed only by becoming least squares | Heads died; the layer did the estimating |
| Gate D, S, 2 (004–007) | Detector, segmenter evidence, bearing weights | Learning +0.007 beyond two classical rules | The components relearned a zig veto and a fading memory |
| Gates 3, 4 (008–009) | Calibration heads | Stopped at validation | A quadratic rule in three sds reproduced 72% of the margin |
| 012, 037 | Direct real-time regressor, 2 × 10⁷ scenarios | Ahead of every attainable real-time classical system in range (1.14 clean, 1.48 under bearing errors, against `cut-hard`) | The qualification. Registered as a control, never carried; 1.13–1.16 × the bound on held course where least squares is 1.01; worse in course and speed |
| 016 | Direct whole-period model, 1.25 × 10⁷ periods | Lost to `ctl` by about 20% as registered; its own track 0.71 of `ctl` on Annex B | See below |
| Proposer check (1 Dec) | 016's model as a start for `ctl`'s search | Equal accuracy, 2–5 × faster | The evidence picks the same history either way |

Three findings from spec 016's test record (`experiments/20261114-tl4/`) decide what a new
experiment should be.

1. **The learned track is imprecise exactly where the data are informative.** On rows where
   the bound is tight its range efficiency is 2.9 to 3.2 against `ctl`'s 1.8 to 2.5; on
   held-course targets it is 0.62 of `ctl` (efficiency 1.45 against 0.95). The panel put it
   at 2.8 times behind where the bound is tight.
2. **It already holds its own where the data are not.** On busier targets than the prior
   expects (the shifted split), its own track is level with `ctl` in range (1.01
   [0.90, 1.13]) despite finding 1: a win where the bound is loose cancels the loss where it
   is tight. That split is where `ctl` has its largest gap (2.1 × the bound) and where two
   classical remedies failed (specs 017, 018).
3. **More of the same will not close it.** Error fell as data to the power −0.3; closing a
   factor of 2.8 that way needs about thirty times the data, over $400 a seed.

So the failure is located: a single pass from raw bearings to a state cannot do the
high-precision arithmetic that triangulation needs. Every earlier fix handed the model's
output to a classical solve *afterwards* (016's arc read-out, 037's hybrid, the proposer),
which throws away the model's hedge and returns the classical answer. None put the geometry
inside the model and trained through it; spec 019 lists that as never tested.

## The experiment

**Model.** Spec 016's transformer, run as K = 3 or 4 passes with shared weights. Pass 1 sees
what 016's model saw. Each later pass also sees, for the current track estimate: the bearing
residual in units of the stated sd (measured minus the bearing the estimate implies), and
the estimate's implied velocity and acceleration beside ownship's. A range that is wrong by
a factor shows up as target acceleration at ownship's turns, in proportion (note 16's ghost
relation), so the range error becomes a small, readable residual, and each pass only has to
shrink a residual. The loss is applied after every pass. The network keeps the last word:
no least-squares layer for the heads to die behind, no declared history to get wrong. This
is the pattern that made learned optical flow and visual SLAM precise (RAFT; DROID-SLAM,
trained on synthetic data only; recurrent inference machines). Those are cited from memory
and were not re-read for this note.

**Stage 0, free (CPU, spent seed 341).** From the stored per-period errors, fuse 016's own
track with `ctl` by an oracle choice on the bound. This is the prize if precision were
fixed and nothing else improved. Stop if it is under 5% on the shifted split.

**Stage 1, about $6 (two runs of about 4 h on a T4).** Held-course and Annex B periods only.
Arm A: 016's direct model in full float32 (016 trained in mixed precision, a possible
cause of its own). Arm B: the refining model. Same stream, same budget. Read on a validation
seed: `ctl` ÷ model in range on held-course periods, today 0.62. **Stop unless arm B
reaches 0.80**, and continue to stage 2 only with a path to 0.95. If arm A alone gets
there, the answer is simpler than this proposal and we take it.

**Stage 2, about $18 (three seeds, 9 h each).** The full mix (Annex B, randomised
statistics, quiet targets, bearing errors). Registered before any result, scored once on
fresh seeds against `ctl`, with the search under the split's own prior, 016's direct model
and a precision-weighted fusion of that model with `ctl` as controls.

## What counts as success, and as failure

- **S1, no harm where the model holds.** Annex B and held course: `ctl` ÷ model wholly
  above 0.95 in range, course and speed, with the share of periods twice as bad reported.
- **S2, gain where it does not.** Shifted split and at least one bearing-error split:
  `ctl` ÷ model wholly above 1.00 in range and not wholly below 1 in course or speed.
- **S3, reported only.** Conditions outside training (slow bias, untold sd), and real AIS
  tracks under simulated bearings once spec 049 provides them. That last one is the first
  test in this project where neither side has been told the target's habits.

S1 and S2 both: the first learned model here that answers the project's founding question.
S1 only: an equal of `ctl` at a thousandth of the compute (milliseconds against one to two
minutes a period); useful, and not the success being looked for. S1 fails: the precision gap
is not an architecture problem at this budget, and I would recommend closing direct learned
estimation for good.

## Why it may fail

1. **The headroom is small where the simulator is right.** With perfect search and evidence
   the gain over `ctl` on Annex B is 1.17 [1.10, 1.25] (spec 015). Parity is the realistic
   best there. The case rests on S2.
2. **The shifted-split advantage may be the prior, not learning.** The model is trained on
   a family that includes busier targets; `ctl` is not told that. The search told the true
   prior is 1.15 to 1.17 better than `ctl`, so a learned win of that size or less means
   "knows the simulator", which is why that search is a registered control and why the AIS
   split matters.
3. **Iteration may not buy precision.** The limit could be optimisation rather than
   one pass against several. Stage 1 exists to find that out for $6.
4. **Unrolled training is slower and can be unstable.** Three or four passes cost more per
   update. Spec 016's GPU was waiting on the CPU generator (453 periods a second), so the
   extra passes may be nearly free, but that needs a pilot.
5. **Tails.** 016's tracks were twice as bad as `ctl` in 20 to 37% of periods. A level
   median with that tail is not a pass, hence the share in S1.
6. **A model that wins cannot be carried under today's rules.** The constitution says the
   reported estimate comes from a declared physics layer. Carrying a network's own track
   would be the owner's decision and an amendment.

## What was considered and set aside

- **Scale up 016's model.** Ruled out by finding 3.
- **A learned evidence that re-ranks `ctl`'s candidates.** Capped by the same 1.17, and
  every training example needs a `ctl` search of a minute or more.
- **A learned manoeuvre declaration under mixed bearing errors** (the 5% line nothing
  classical holds). Cheap, under $5, and 016's untuned head already declares a third as many
  false manoeuvres as `ctl`, but it misses more, and on tuning data no threshold was clearly
  better than `ctl`'s. A fair second choice; the refining model would carry the same head,
  so stage 2 reads it at no extra cost.
- **Training on real tracks.** Not the stated objective; real tracks are the test, not the
  training set.

## Cost and order

Stage 0 free, stage 1 about $6, stage 2 about $18, a pilot about $1: about $25 at the
project's measured $0.66 a T4-hour (prices to be checked before launch). No spend before
the owner says so. It would be spec 050, with seeds claimed at registration.

## Addendum, 3 December 2026: stage 0

The owner chose "free check, then stage 1". Stage 0 (`experiments/20261203-rf-stage0/`,
`scripts/research/rf_stage0.py`; spent seed 341, three learned seeds): taking the model's own
rows where the bound on range is 0.05 or more and `ctl`'s where it is tighter gives, as `ctl` ÷
system, 1.17 [1.10, 1.26], 1.22 and 1.20 on the shifted split, 1.12 with correlated errors,
0.99 on Annex B, 0.93 to 0.96 with outliers and 1.02 on held course. The line was 5% on the
shifted split: passed. It is an oracle's choice (the bound is computed from the truth), the
median per-period ratio is 1.00 everywhere, so the gain is a minority of periods, and it is a
floor on the prize only if a precise model keeps the present model's behaviour elsewhere.
Stage 1's control was changed from the note's (see spec 050, "Deviation").
