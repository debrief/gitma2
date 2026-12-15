# Spec 054: validation read of the overnight AIS models (development record)

Not a registered result. Validation seed 402 (sprint validation days for real and wander twins;
Annex B generated), timelate run 48230658379 scored through tlmerge run 48266664376
(`configs/timelate/merges/ais054-val.json`). Models run on CPU by
`scripts/research/ais054_read.py`; ctl's tracks and the other systems' errors from the stored
record. Real periods have 1441 rows; the models read the first 1440 and carry the last row on
at constant velocity.

Models: big-s1, big-s2 (8 x 384, AIS thirds mix, 27,000 updates on L4-8C); ctl-arm (stage 1b's
size, warm-started from stage 1b, same mix, 40,000 updates on T4-4C); s1b (stage 1b, simulation
only). Seed 3 (run 48182225820, checkpoint d8fd65f6...) was read after it finished: real 1.47 [1.28, 1.69], Annex B 0.73 [0.57, 0.91].

Readings (pass 4; tables.md):
- Real AIS validation tracks: every AIS-trained model beats ctl by about 1.5 in range (median
  per period 1.36 to 1.41), 1.3 in course, 1.55 in speed; C″ ÷ model about 2.0 and the
  true-history reference (derived manoeuvres, times held) ÷ model about 2.1. Still about 9 x the
  bound in range. Gain in every third of the bound, smallest where the bound is tight (1.16 to
  1.26).
- Wander twins: about 1.32 over ctl.
- Annex B (60 periods): harm, ctl ÷ model 0.72 to 0.81 in range, 0.52 to 0.63 in course; the
  sim-only stage 1b also reads 0.82 here.
- The large model adds nothing over the warm-started control arm (1.46 / 1.47 against 1.51).
- Mixing in AIS is what helps: stage 1b reads 0.92 on real.
- The true-history reference on real tracks uses manoeuvres derived from smoothed AIS (blind to
  slow turns; spec 049), so it is no ceiling there.

## The classical AIS-fitted smoother (`ais-smooth`)

`src/tma2/timelate/aissmooth.py` and `configs/timelate/aissmooth.json` copied unchanged from
branch claude/project-thread-w0aefx at 87c39abb (sha256 0a464fc3... and 8b684858...), run by
`scripts/research/ais054_smooth.py` from `ctl`'s stored declared track (every sixth row,
interpolated to every row; the start's errors match the record to 6e-5). ctl ÷ ais-smooth:
real 1.08 [0.96, 1.20] (course 1.12, speed 1.19), wander 1.03, **Annex B 0.37 [0.27, 0.51]**
(a motion prior fitted to real ships smooths through Annex B's sharp manoeuvres). The AIS models
beat it on real tracks by about 1.4 (median per period 1.16).
