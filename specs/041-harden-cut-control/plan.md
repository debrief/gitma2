# Implementation Plan: harden the cut control on held course

**Spec**: [spec.md](spec.md) · **Date**: 2026-11-29

## Summary

The cut control's search is kept as registered and its last step, the declaration, is opened:
one search per scored moment stores the whole elimination path, and a declaration is then
chosen by a margin, a quiet probability and an optional gate on a split scan. A grid of
declaration settings is evaluated from one development run on spent seed 321, the setting is
chosen by a rule written beforehand, checked on spent seed 374, and scored once on fresh seed
375 through the standard scorer. Cheaper searches (warm start, one prior) are measured beside.

## Constitution check

| Principle | How it is met |
|---|---|
| Types once in LinkML | Prediction rows are the existing schema; study records are JSON. |
| Seeded randomness only | Data from `tma2-generate`; nothing random in the control. |
| Declared physics layer | The reported estimate is the time-late arc model's declared track, as spec 039's cut control (a classical declared model); the told-truth solve, C″-robust and one leg are scored on the same rows. |
| References on the same rows | `tma2-gh` scores every system on the same rows in the quoted run. |
| Efficiency per slice | Ratios by thirds of the range bound. |
| Three seeds | Not applicable: nothing trained. |
| Mock data only | Simulator data only. |

## Structure

```
src/tma2/headroom/hard.py     cut_path (the elimination path), declare (margin, quiet, gate), Search (cheaper searches)
src/tma2/cli/hcut.py          tma2-hcut: paths at every scored row, per search variant
src/tma2/cli/hpredict.py      --kind cut --cut '{margin, quiet, gate, search}' for the quoted run
.github/workflows/sl.yml      tool hcut
configs/hc/protocol.json      the grid, the selection rule's line, the registered setting
scripts/research/hc_eval.py   grid evaluation from the paths; hc_match.py one-to-one matching
experiments/<date>-hc-dev/    development (seed 321), check (seed 374)
experiments/<date>-hc-decision/, experiments/<date>-hc/   decision record; quoted run (seed 375)
```

## Order

1. `hard.py` with tests: equals the cut control at margin 1, quiet 0.01, no gate; quiet term
   equals the time-late code's; causal.
2. Development runs on seed 321: manoeuvring (clean, primary; full, warm, warm with one prior)
   and held course (clean, primary, correlated, outliers; full, warm).
3. The grid and the selection rule are fixed in `configs/hc/protocol.json` before the runs are
   read (research R3). `hc_eval.py` applies them.
4. Check the chosen setting on seed 374 (a second spent seed); a setting that fails the 5% line
   there is reported as such, not re-tuned on 374.
5. `tma2-hpredict --kind cut --cut`; decision record; quoted run on seed 375 through
   `headroom.yml`; held course and manoeuvring.
6. Three reviewers; one page for the owner; write-up and slides; AGENTS.md.

## Stop conditions

- No grid setting halves the primary-condition false-declaration rate within the 5% line on
  seed 321: register that as the result; the quoted run then scores the best setting found and
  the unhardened control, and the trade rule is expected to return "kept" or "undecided".
- `hard.py` at the default declaration differs from the cut control on development data: stop.
