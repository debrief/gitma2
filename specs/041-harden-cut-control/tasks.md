# Tasks: harden the cut control

- [x] T001 `headroom/hard.py`: `cut_path`, `declare`, `Search`, `Warm`; tests (equivalence, rule, quiet term, causal)
- [x] T002 `tma2-hcut`; `sl.yml` tool `hcut`; run files `configs/sl/runs/hc-dev-{man,held}.json`
- [ ] T003 `configs/hc/protocol.json`: grid and selection line, before the runs are read
- [ ] T004 `scripts/research/hc_eval.py`: grid evaluation (false declarations; hardened ÷ unhardened in range, course, speed; each measure alone)
- [ ] T005 Development runs on seed 321; record `experiments/<date>-hc-dev/`
- [ ] T006 Check on seed 374
- [ ] T007 `tma2-hpredict --kind cut --cut`; equivalence test with `hard.py`
- [ ] T008 `scripts/research/hc_match.py`: one-to-one matching, chance overlap, misses of detectable changes
- [ ] T009 Decision record; quoted run on seed 375 (held course and manoeuvring)
- [ ] T010 Records, three reviewers, owner page
- [ ] T011 Write-up, slides, AGENTS.md
