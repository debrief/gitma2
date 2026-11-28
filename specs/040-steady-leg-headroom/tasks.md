# Tasks: steady-leg headroom

- [x] T001 E0: the solve's assumptions from the code (`e0.md`)
- [x] T002 E3: `headroom/variants.py` (`alter`, `BoundedLayer`), `tma2-hpredict --kind bounded --bounds --truth-variant`, tests
- [x] T003 E3: `configs/sl/protocol.json`, `scripts/research/sl_plan.py`, `headroom.yml` keys
- [x] T004 E1: `headroom/omit.py`, `tma2-omit`, tests (cut-offs, causality, noise-free non-negative)
- [x] T005 E2: `detect/scan.py`, `tma2-scannull`, tests (null, step found, editing, truth isolation)
- [x] T006 Workflow `sl.yml`; run files `configs/sl/runs/{e1,e2}-dev.json`
- [ ] T007 Development runs on seed 321: `headroom/sl-e3-dev`, `sl/e1-dev`, `sl/e2-dev`
- [ ] T008 `scripts/research/sl_e1.py`: join omission costs with C″, `c2-edit`, `cut-ctl` outcomes; shares with engagement bootstrap; strata (kind, range, ownship zig in the following leg); tolerances 60/120/240 s
- [ ] T009 `scripts/research/sl_e2.py`: null quantiles and false-split rate by condition, window and variant; threshold table; unit conversion
- [ ] T010 `scripts/research/sl_e3.py`: variant ÷ T0 paired ratios, by thirds of the bound, clipped counts; the bounded solve's tail
- [ ] T011 Cut control on held course: false-declaration rate (FR-022), a `headroom.yml` plan on the held-course ranges
- [ ] T012 Costs file for T-det from E1; T-det and T-det-bounds runs
- [ ] T013 Development records `experiments/<date>-headroom-{e1,e2,e3}-dev/`
- [ ] T014 Decision record: estimands, rules on intervals, forecasts, comparisons written beforehand
- [ ] T015 Quoted runs on seed 374 (E1, E2, E3), once
- [ ] T016 Records with READMEs; three reviewers; `review.md`
- [ ] T017 Brief section 11 marked confirmed / revised / rejected; one-page owner summary
- [ ] T018 Write-up, slides post, AGENTS.md; PR
