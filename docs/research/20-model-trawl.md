# 20. Three radically different learned models for time-late TMA: trawl and sprint plan

Research sprint, 6 December 2026 (owner: "a WIDER trawl of potential model shapes/dimensions/
strategy, come up with 3 radically different models, and see if they solve the problem";
$30 of Modal; train and test on AIS tracks). Nothing in this note was run. Sizes are guesses
and are labelled as such.

## What "solve the problem" means here

The standing time-late system is `ctl`. A learned model solves the problem if, on data none of
it has seen, it is **better than `ctl` where `ctl` is weak and not worse where it is strong**:

- real target tracks (AIS, simulated ownship and bearings): `ctl` ÷ model in range wholly
  above 1, course and speed not wholly below 1;
- Annex B targets: `ctl` ÷ model not wholly below 0.95 in range, course or speed;
- reported beside: busier targets (shifted), bearing-error splits, the calibrated wander twin,
  thirds of the bound, median paired ratio and share twice as bad, cost per period.

That is registered before any fresh test is scored (fresh seeds from 398, fresh AIS days).

## Why earlier learned models did not solve it (from the records)

Every earlier attempt asked one network to map bearings to a state (specs 012, 016, 050) or
put learning into a small part of a classical pipeline (Gates 1 to 4, specs 051, the proposer
check). Two facts decide what is worth trying next:

1. **Precision.** Token-to-state networks are 1.5 to 3 times less precise than `ctl` where
   the geometry fixes the answer, and scale as data to the power −0.3 (spec 016). The
   refining passes of spec 050 narrowed but did not close this.
2. **The prior is the lever.** Every bearing history is matched exactly by ghost targets
   O + λ(T − O) with an extra manoeuvre at each ownship turn (note 16). With a free number of
   manoeuvres, range is fixed by the manoeuvre prior. With a correct prior and perfect search
   and evidence the headroom over `ctl` is only about 1.17 (spec 015). `ctl`'s large gaps are
   where its hand-written prior is wrong: busier targets (1.7 to 2.1 from a reference), and
   real tracks (2.1 times worse than on Annex B twins, spec 049), where slow course wander
   that the classical wander model could not absorb (spec 052).

So a learned model can only win by (a) knowing a better prior than a hand-written one, (b)
reading the geometry precisely instead of computing it in its weights, or (c) giving a
correct posterior where `ctl`'s Laplace evidence and single declared history fall short.
Learning cannot recover range from the bearings themselves: self-supervised bearing
reconstruction or information-maximising compressors are ruled out by the ghost family.

## The trawl

Axes considered, with the verdict for each. An independent literature pass (about 20 sources,
listed at the end) reached the same short list.

| Axis | Options considered | Verdict |
| --- | --- | --- |
| What is learned | state from bearings; a correction; a judge; a proposer; **a prior over target motion**; **a geometric representation**; **a posterior over histories**; a noise model; an ownship policy | The three in bold are untried and each attacks a different lever above |
| Input | raw tokens (tried); normal points; bearing-time image; **hypothesis cost volume**; residuals of a current track (tried, spec 050) | A cost volume is the learned-stereo answer to "the net cannot triangulate" |
| Output | point (tried); mean and variance (tried); **density over range at every moment**; **samples / multiple tracks**; **set of manoeuvres with a count** | Multimodal outputs match the ghost ambiguity; points average across modes (a likely cause of the course and speed losses) |
| Inference | one pass (tried); unrolled passes (tried); **test-time optimisation of an exact likelihood under a learned prior**; **importance sampling with a learned proposal**; diffusion guidance; deep equilibrium | Exact-likelihood inference keeps `ctl`'s precision by construction |
| Backbone | transformer (tried); Mamba/S4; neural operator; CNN; set (DETR) decoder; flow; diffusion; learned Kalman smoother | A new backbone in the token-to-state paradigm is not radical. Learned smoothers (KalmanNet/RTSNet) win only over mismatched smoothers; ours are 4 to 10 times behind `ctl`: set aside |
| Training data | Annex B; randomised statistics (tried); **real AIS tracks**; **calibrated twin (spec 052)** | Owner chose AIS for training and test (2026-12-06) |
| Training strategy | supervised on truth (tried); distillation from posteriors; simulation-based inference; self-supervised; domain adaptation; RL | Domain adaptation fails under prior shift (our main shift); distillation only speeds convergence to the same Bayes answer; RL search: search is not the limit |
| Extra information | charts/lanes; frequency line; vessel class | The largest possible gain (a ghost at half range is not in the lane), but a scope change: noted for the owner, not in this sprint |

## Three designs

They differ in what is learned (a prior, a representation, a posterior), and none is a
token-to-state regressor.

### A. A learned prior over target motion, with the exact bearing likelihood at test time

- **Model.** A generative model of target kinematics alone: course and speed over two hours
  at 30 s (240 steps), invariant to rotation and translation. Score-based (diffusion) 1-D
  U-Net, about 3 million parameters. No bearings and no ownship in training, so one prior
  serves any ownship geometry and any bearing-error model without retraining.
- **Data.** Real AIS two-hour periods (newly fetched training days) mixed with the calibrated
  twin and Annex B at high volume.
- **Inference.** The track whose velocity history the prior finds plausible and whose
  positions fit the measured bearings: MAP of exact bearing likelihood plus learned log prior
  (position integrated from velocity; the start position profiled in closed form), multi-start
  from `ctl`'s candidates and from prior samples. Also: re-score `ctl`'s stored candidate
  histories by the learned prior in place of the hand-written one.
- **Why it might win.** It is the only way a better prior than a hand-written one can enter,
  and AIS wander is exactly where `ctl`'s prior failed. Estimates stay a fit to the bearings,
  so precision where the geometry is tight is `ctl`'s.
- **Why it might fail.** A prior that tolerates wander may also tolerate ghost kinks; AIS is
  merchant shipping (about one manoeuvre a period); test-time optimisation may be stiff.
- **Kill test first (about $2).** Ghost discrimination on held-out real development tracks
  and Annex B twins: for each true track and its exact ghosts at λ = 0.5, 0.7, 1.4, 2, does
  the learned prior rank the truth first more often than `ctl`'s prior and the prior fitted
  to real tracks (spec 049)? If not, no inference scheme on top can help: stop.

### B. A range-hypothesis cost volume read by a network (the learned-stereo analogue)

- **Model.** Given the measured bearing line u(t), the target is O(t) + r(t)u(t): the only
  unknown is the range function. Build a lattice of time (one-minute normal points) by
  log-range (64 bins). Each cell carries the local constant-velocity fit cost and the implied
  velocity over several window lengths; each neighbouring pair carries the implied
  acceleration. A small 2-D CNN with a transformer along time reads the volume and outputs,
  at every minute, a density over range bins with a sub-bin offset (soft-argmin), and course
  and speed read from the implied velocities.
- **Why it might win.** The network selects and interpolates among hypotheses the geometry
  has already scored; it does not triangulate. Its output is a range density at every moment
  (honest multimodality), and no leg-and-arc structure is assumed, so wander is just a smooth
  path.
- **Why it might fail.** The volume holds no more information than the bearings, and the
  ghost ridge is flat in it: on Annex B the expected result is parity. Bin resolution and
  window length may cost precision.
- **Kill test first (free, CPU).** Dynamic programming over the lattice with hand-set costs
  (no learning), then an arc polish: is the lattice path within 1.2 of `ctl` on rows where
  the bound is tight? If not, the representation loses precision: stop before any GPU run.

### C. An amortised posterior over manoeuvre histories, corrected by importance weights

- **Model.** A set decoder (DETR-style) on top of spec 050's trained encoder: a count of
  manoeuvres, and per manoeuvre a conditional flow over its time, kind and size, with a flow
  over the starting state. Samples are weighted by exact prior times likelihood over
  proposal: no Laplace approximation, no greedy search.
- **Why it might win.** Honest history probabilities, alternative tracks and intervals: the
  outputs specs 046 and 047 could not make showable classically. The weights also flag the
  periods where the network is wrong.
- **Why it might fail.** With 1,440 bearings at 1° the posterior is sharp in about 20
  dimensions, and a proposal even twice too broad gives almost no effective samples; it
  inherits `ctl`'s prior, so it does nothing for real tracks. This is the long shot.
- **Kill test first (free, CPU).** Importance-sampling efficiency with an idealised proposal
  (the true history; a Gaussian at twice the Laplace sd around the posterior mode) on spent
  periods. Under 0.1% of samples effective, a learned proposal cannot do better: stop
  without spending. If it passes, train the decoder (about $6) and read effective sample
  share and the reliability of history probabilities by manoeuvre count.

## Data: a larger AIS set (owner, 2026-12-06)

New selection `configs/real/selection-sprint.json`: three days a fortnight of 2025 not
fetched by specs 049 or 052 (78 days), up to 100 vessels a class a day, days and vessels split
by a new salt into training 3 : validation 1 : test 1 (a vessel's bucket must match its
day's). Raw rows stay on the results branch, not on `main` (about 5 MB a day). Test days are
not opened until the registered test. Only the target track is real: ownship and bearings stay
simulated.

## Budget and order

| Step | Cost | Stop if |
| --- | --- | --- |
| AIS fetch, track bank | CI, free | fewer than 10,000 training periods |
| B lattice check, C efficiency check | CPU, free | as above |
| A prior, ghost test | about $2 | truth not ranked above ghosts better than the hand-written priors |
| A full prior, B network, C decoder (survivors only) | about $6 each | development reading on spent seeds misses its line |
| Reserve: three seeds of a survivor | about $8 | |

Total at most $30 by the ledger (`gputrain.yml` guard raised for December by the owner's
allowance; December spend before this sprint $16.12). Development readings on spent seeds
(341, 383 and spec 049's validation days); a survivor is registered and scored once on fresh
seeds and fresh AIS days, with a critical review.

## Outcome (2026-12-07): none of the three solves the problem

Development data only; nothing registered, no fresh seed or AIS test day opened. Modal spend
$0.73 of the sprint's $30.

- **B, range cost volume: stopped at its free kill test.** A hand-cost path through the lattice
  is 6 to 11 times worse than `ctl` (`experiments/20261206-s20-killtests/`): in a 20-minute
  window range rate is set by the bearings' curvature alone, so range information is not local
  and these two hand-tuned cost forms (20 periods) cannot hold it.
- **C, amortised posterior with importance weights: held, not trained.** Its idealised check
  passes (0.70% effective on Annex B, 0.13% shifted), but its weights carry `ctl`'s own prior and
  likelihood, so at best it returns `ctl`'s posterior, and it cannot reach the real-track gap.
- **A, reshaped as a learned judge of tracks on the same bearing lines** (cheaper than the
  diffusion prior, same job; `src/tma2/s20/`). Trained contrastively on 39,025 periods (generator
  tracks, real AIS targets of 51 training days, wander twins; no range features). It finds the
  truth among 16 deformations in 0.87 of held-out periods, yet:
  - re-ranking `ctl`'s track along its bearing lines changes nothing (ctl ÷ judge 1.00 on 130
    real, 130 calibrated-twin, 58 Annex B and 59 shifted periods), by construction: its
    negatives all kink at the ownship's turns, so it learned that shortcut;
  - shown the truth beside `ctl`'s track, it prefers the truth on real targets in 0.59 (about
    two standard errors from a coin) and not on simulated ones (0.43 Annex B, 0.16 shifted);
  - choosing among `ctl`'s own histories (owner 2026-12-07): alone a constant rule (always no
    manoeuvre, 0.46 real), added to the evidence 1.07 [0.94, 1.21] real and 0.89 [0.79, 1.00]
    twin, and no weight rescues it. By the owner's rule
    nothing more was spent (`experiments/20261207-s20-a-dev/`).

What the sprint adds to the record: the best of `ctl`'s top three histories by evidence is
about 1.2 times better in range than its declaration on real and twin periods (best of all
refits in hindsight 2.4, an upper limit scored on its own selection error), so choosing among
histories still leaves something; a plausibility judge that does not see the bearings cannot choose, because the
histories it would prefer fit the bearings worse. A learned chooser would have to be trained on
`ctl`'s own candidate sets (hard negatives, with the bearings' fit as an input): that is a
learned evidence, close to specs 016 and 051, which did not beat `ctl`.

## Sources from the literature pass

Opened: DPS (arXiv 2209.14687); deep equilibrium inverse problems (2102.07944); DiffuTraj
(2410.09550); MoGe-2 (2507.02546); SlotFlow (2511.23228); Dingo-IS (2210.05686); flow-matching
posterior estimation (2305.17161); learned trans-dimensional proposals (2608.12392);
physics-informed flows for angles-only orbit determination (2606.30936); RTSNet (2110.04717);
domain adaptation for SBI under shift (2502.04949); ROPE (2405.08719); diffusion approximating
particle smoothers (2406.00561). From search results or memory only: TrAISformer, TrackDiffuser,
DnD filter, DiffPF, DiffPIR, PSMNet/GC-Net/RAFT/MVSNet cost volumes, DETR.
