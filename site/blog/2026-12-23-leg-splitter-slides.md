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

**When to believe a turn**: the share of stated turns that were real, by how far the best history
with the turn is ahead of the best one without it. The line for "cannot tell" was read from this
same data after scoring.

## Reproducing the figures

```bash
python scripts/research/split_charts.py --out-dir site/static/img/2026-12-23-leg-splitter
```

The records are `experiments/20261223-splitter-fresh/` (`tables.md`, `turn-doubt.md`,
`browser-port.md`).

## Not achieved

- The fan's 90% range band is too narrow when the target turns: it held the truth 56% of the time
  on the legs found, and 65% on the true legs.
- With wild, correlated and biased bearings the splitter finds half the turns and invents almost as
  many, and the "cannot tell" mark does not help.
- A steady target is given a turn about once in ten periods, usually marked "cannot tell".
- No real tracks, and no panel review of the test record.

## Next

- Recommended: draw the bands from the search's own fits and check their coverage.
- From 1 January: finish the two part-trained networks and judge them by the rule written before
  launch.
