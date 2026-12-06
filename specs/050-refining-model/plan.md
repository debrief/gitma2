# Plan: spec 050

**Constitution check**: types unchanged (configuration fields only; schema entry owed with spec
016's own, as `PERIOD_FIELDS` notes); seeded randomness only (stream seed 390 claimed); the
model's own track is not a declared physics layer, so nothing here is carried (as specs 012 and
016); controls on the same rows (`ctl`, spec 016's model, the twin); three seeds are stage 2's.

1. **Stage 0** `scripts/research/rf_stage0.py` → `experiments/20261203-rf-stage0/`.
2. **Model** `regress/refine.py` (`prepare`, `features`, `refine_inputs`), `Regressor.forward_passes`,
   `train.period_loss` over passes, monitor by family and for the first pass. Tests
   `tests/unit/test_refine.py`.
3. **Launcher** a T4 with four reserved cores (`T4-4C`); ledger by month.
4. **Pilot** `gputrain/rf-pilot` (15 min): periods a second, so that both arms fit the cap at
   equal updates.
5. **Stage 1 runs** `gputrain/rf-s1-geo`, `gputrain/rf-s1-twin` (a minute apart).
6. **Reading** `scripts/research/rf_stage1.py`: generate seed 341's `quiet` and `man2` splits,
   run `tma2-tlpredict` for each model, score rows with `timelate.score`, join with the stored
   control, check `learned-s1` reproduces → `experiments/<date>-rf-stage1/`.
7. Report to the owner with the stop rule's output; stage 2 only on a new go-ahead.

Risks: unrolled passes unstable (detached inputs, zero-initialised correction head, gradient
clipping as spec 016); mixed precision (geometry in float32); Modal start-up failures (the new
function is defined at module scope with its decorator, as the gotcha requires).
