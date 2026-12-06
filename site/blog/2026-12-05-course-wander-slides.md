---
title: "Slides: slow course wander"
date: 2026-12-05T20:00
tags: [slides, spec-052]
---

import Slides from "@site/src/components/Slides";

Spec 052 added real course wander to the simulated twins and gave the time-late control a
likelihood that allows for it. On development data the control lost at every intensity, so the
study stopped before registration. The twin with wander made `ctl` at least as bad as on real
tracks. The critical account is the [write-up](/blog/2026/12/05/course-wander); this post is its
illustrated companion.

<!-- truncate -->

<Slides slug="2026-12-05-course-wander" />

## What the figures show

- **Ranges**: course range over 15-minute windows inside quiet stretches, by quantile, for real
  targets, Annex B twins and wander twins, on spec 049's validation days. Annex B twins read 0
  everywhere, drawn at 0.05 for the log axis.
- **Ratios**: `ctl` ÷ `ctl-w` in range per period, by wander intensity k and kind of target.
  The dot is the geometric mean, the bar its 95% day-bootstrap interval, the dash the median.
- **Kinds**: `ctl`'s errors on real tracks over each kind of twin, and on wander twins over
  Annex B twins, in range, course and speed.

All from 97 periods of spec 049's validation days (spent seed 382): development data, not a
test.

## Reproducing the figures

```bash
uv run python scripts/research/wander_charts.py --out-dir site/static/img/2026-12-05-course-wander
```

The charts read `experiments/20261205-wander-dev/twin-check-val.json` and
`experiments/20261205-wander-ctlw-dev/summary.json` only. A sidecar beside each SVG names their
digests and the commit.

## Not achieved

- A wander intensity to register: the stop line fired, and no fresh seed was spent.
- A measure of how much of `ctl`'s real-track gap wander explains: the bank's wander is too
  strong to say.
- Any other wander model in `ctl`.
- Course-over-time and track plots: the stop came before the test whose periods they would
  have shown.

## Next

Step 2 (the wander's posterior mean in the track) stopped by its rule, and a confirming read on
spec 049's spent test days did not confirm its real-track gain (1.06 [0.99, 1.14]; records
`experiments/20261205-wander-ctlw-dev2/` and `-confirm/`). The owner's choice: stop the
real-track line here, or calibrate the bank and register the wander twin as the simulation
stand-in.
