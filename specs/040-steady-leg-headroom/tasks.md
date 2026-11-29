# Tasks: steady-leg headroom

- [x] T001 E0: the solve's assumptions from the code (`e0.md`)
- [x] T002 E3: `headroom/variants.py` (`alter`, `BoundedLayer`), `tma2-hpredict --kind bounded --bounds --truth-variant`, tests
- [x] T003 E3: `configs/sl/protocol.json`, `scripts/research/sl_plan.py`, `headroom.yml` keys
- [x] T004 E1: `headroom/omit.py`, `tma2-omit`, tests (cut-offs, causality, noise-free non-negative)
- [x] T005 E2: `detect/scan.py`, `tma2-scannull`, tests (null, step found, editing, truth isolation)
- [x] T006 Workflow `sl.yml`; run files `configs/sl/runs/{e1,e2}-dev.json`
- [x] T007 Development runs on seed 321: `headroom/sl-e3-dev`, `sl/e1-dev`, `sl/e2-dev`
- [x] T008 `scripts/research/sl_e1.py`: join omission costs with C″, `c2-edit`, `cut-ctl` outcomes; shares with engagement bootstrap; strata (kind, range, ownship zig in the following leg); tolerances 60/120/240 s
- [x] T009 `scripts/research/sl_e2.py`: null quantiles and false-split rate by condition, window and variant; threshold table; unit conversion
- [x] T010 `scripts/research/sl_e3.py`: variant ÷ T0 paired ratios, by thirds of the bound, clipped counts; the bounded solve's tail
- [x] T011 Cut control on held course: false-declaration rate (FR-022), a `headroom.yml` plan on the held-course ranges
- [x] T012 Costs file for T-det from E1; T-det and T-det-bounds runs
- [x] T013 Development records `experiments/<date>-headroom-{e1,e2,e3}-dev/`
- [x] T014 Decision record: estimands, rules on intervals, forecasts, comparisons written beforehand
- [x] T015 Quoted runs on seed 374 (E1, E2, E3), once
- [x] T016 Records with READMEs; three reviewers; `review.md`
- [x] T017 Brief section 11 marked confirmed / revised / rejected; one-page owner summary
- [x] T018 Write-up, slides post, AGENTS.md; PR
- [x] T019 After the panel: fix the bounded layer's lower-limit Jacobian; post-hoc supplement (recency, join, corrected limits, told-truth without C″'s misses)

Not done (see `experiments/20261129-headroom-summary/review.md`): one-at-a-time omission, the
scan's power on short windows, one-to-one matching, C″'s transitions with true times substituted.
