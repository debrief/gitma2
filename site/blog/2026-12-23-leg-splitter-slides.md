---
title: "Slides: a better leg splitter behind the fan display"
date: 2026-12-23T12:00
tags: [slides, spec-055]
---

import Slides from "@site/src/components/Slides";

The demonstrator's fan display now finds the target's turns with a search over whole manoeuvre
histories, helped by an already trained network. It passed a check on fresh simulated data whose
rules were written beforehand. Turns are drawn as intervals, and marked "cannot tell" where the
bearings do not decide.

<!-- truncate -->

<Slides slug="2026-12-23-leg-splitter" />

## What the figures show

**Turns found and invented**: 250 fresh periods with bearings lost during and after each ownship
turn. The new splitter finds 374 of 492 turns and invents 38; the display's old one found 228 and
invented 127. It is level with `ctl`, the standing control.

**Four examples**: for each period, a track plot beside a timeline of ownship's course and speed, the
bearings, the target's course, and the turns that were true, found by the old splitter and found by
the new one. The periods were picked by a rule printed on each figure: the median gain, the worst
loss, a steady target given a turn, and the median with all four bearing errors. They come from
development data (used seed 341), not the fresh test.

**When to believe a turn**: the share of stated turns that were real, by how far the best history
with the turn is ahead of the best one without it. The line for "cannot tell" was read from this
same data after scoring.

## Reproducing the figures

```bash
python scripts/research/split_charts.py --out-dir site/static/img/2026-12-23-leg-splitter
python scripts/research/split_example_charts.py --out-dir site/static/img/2026-12-23-leg-splitter
```

The records are `experiments/20261223-splitter-fresh/` (`tables.md`, `turn-doubt.md`,
`browser-port.md`) and `experiments/20261223-splitter-examples/`.

## Not achieved

- The fan's course band is a little narrow on turning targets (the 90% band holds 82 to 84%). The
  range band was much too narrow (56%) and is repaired: 92 to 96% on other development periods with
  clean or lost bearings, 83% with messy ones (`experiments/20261223-fan-bands/`).
- With wild, correlated and biased bearings the splitter finds half the turns and invents almost as
  many, and the "cannot tell" mark does not help.
- A steady target is given a turn about once in ten periods, usually marked "cannot tell".
- No real tracks, and no panel review of the test record.

## Next

- From 1 January: finish the two part-trained networks and judge them by the rule written before
  launch.
