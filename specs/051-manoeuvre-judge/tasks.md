# Tasks: spec 051

- [x] T001 Step 0 on spent seed 341 (`scripts/research/judge_step0.py`, `experiments/20261204-judge-step0/`)
- [x] T002 Fresh-period shard and reader (`scripts/research/judge_fresh.py`), workflow `judge/**`
- [x] T003 Protocol, registration, seed 392 claimed (`experiments/20261204-judge-decision/`)
- [x] T004 Test run on seed 392, scored once; record (`experiments/20261204-judge/`: harm by the rule)
- [ ] T005 Review, slides post
- [x] T006 The trained judge (owner 2026-12-05, "Train a judge for the job (about $5)", a departure from the stop rule):
  - [x] registered (`experiments/20261205-judge2-decision/`, `configs/judge/protocol-2.json`; seeds 393 stream, 394 validation, 395 test)
  - [x] trained (`gputrain/judge-ft`, run 47506111751)
  - [x] thresholds chosen on validation (`experiments/20261205-judge2-val/`)
  - [x] test scored once (`experiments/20261205-judge2/`): trained judge not shown, untrained cap at 0.1 holds, training not shown
