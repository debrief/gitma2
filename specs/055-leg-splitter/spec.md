# Spec 055: a better leg splitter for the demonstrator

**Owner**: 2026-12-23, decision card on research note 21: "Same, plus retrain the network" (a
free fresh-seed check of the new search, two network seeds trained on Modal capped at $8, and
the search built behind the fan display if it holds up).
**SRD**: §1 (a learned component with explicit geometry), §5 (registered before its result).
**Kind**: a registered study, not a gate. Time-late mode.

## Why

The demonstrator's joined-legs splitter found 90 of 187 target turns on development data
(`docs/research/21-leg-splitter.md`). The time-late control's evidence search found 133, and the
search with a trained network's turns as extra starting points 135, with fewer invented and less
range error once ownship's turns cost bearings. Those periods also chose the network's weight,
and the search compared there left out the control's start from C″, with which spec 045 found the
network added nothing.

## Requirements

- **FR-001** Systems, on the same bearings: `joined` (the display today), `ctl` (the standing
  control, both its starts), `search` (note 21's search, classical, nothing
  learned, declaring its history by `ctl`'s own rule: margin 1, quiet probability 0.01) and
  `search+net` (the same with the network's turns as extra candidates and 0.1 × its
  log-likelihood in the score). A solve told the true turns is reported beside.
- **FR-002** Two candidates for the display: `search+net` and `search`. The rules are written in
  the plan before seed 412 is generated. The first asks whether to build at all (better than the
  display today); the others whether anything is lost against the standing control and on steady
  targets.
- **FR-003** If both candidates pass, `search` is built unless `search+net` is shown better: the
  simpler system wins a tie.
- **FR-004** The network is trained on for what it never met: bearings lost around ownship's
  turns, three or more ownship turns, targets from 0.6 km, an untold sd and a bias
  (`configs/regress/split-mix.json`). It is used only if it passes the kill rule written before
  its launch (`configs/split/train-check.json`); then it enters the fresh-seed check as a third
  candidate beside the untouched one.
- **FR-005** Built behind the fan display only what passes. A port is checked against Python by
  its decisions.

## What would make us stop

No candidate better than the display's splitter on fresh periods; or a loss against the standing
control. The retrained network stops on its own rule without stopping the search.

## Not in scope

Real-time; changing `ctl`; real tracks (note 21's readings are all from the simulator).
