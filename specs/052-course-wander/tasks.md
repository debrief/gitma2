# Tasks: spec 052

- [x] T001 Spec, kickoff post, PR 74.
- [x] T002 US1: `scripts/research/wander_char.py`, `experiments/20261205-wander-dev/`; spec amended.
- [x] T003 Wander bank: `scripts/research/wander_bank.py`, `real/wander/bank.npy` and `bank.json`; speed OU-mix fit; digest test.
- [x] T004 `real.wander.wander_twin` and split kind `wander`; tests (twin unchanged, zero row equals twin, deviation added).
- [x] T005 `timelate/wander.py`: covariance, low-rank whitening, residual swap, `solve_ctl_w`; tests (dense check, k → 0 equals `ctl`, swap restored).
- [x] T006 `timelate/run11.py` and `tma2-tlsolve` runner `run11`; a local smoke run on two periods; timing.
- [x] T007 Development plan `tl-w-dev.json` on spent seed 382 (validation days only; the rule chooses there); CI run 47509048022; `wander_dev_read.py`, `wander_dev_extra.py`. **The rule found no k: the stop line fired** (`experiments/20261205-wander-ctlw-dev/`). Power for W1 not computed: nothing to register.
- [x] T008 `configs/real/selection-052.json`; fetch fresh days on CI into `real/ais-052/`.
- [ ] T009 Decision record, digests, `registration.json`, seeds claimed; `real/study52.py`. Not done after the stop: `real/study52.py` written (unused); no registration, no seed claimed.
- [ ] T010 Validation (soundness), then test, scored once. Not run after the stop.
- [x] T011 Review of the stopped record (one critical reviewer, as spec 042), write-up, slides post, AGENTS.md entry.
