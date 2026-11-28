---
title: "Slides: a classical system told how targets manoeuvre"
date: 2026-11-29T11:00
tags: [slides, spec-039]
---

import Slides from "@site/src/components/Slides";

Spec 039 built two classical controls told what the learned regressor is told and scored them on
a fresh seed. The deck shows the test record and what the review panel made of it. The critical
account is the [write-up](/blog/2026/11/29/prior-informed-control); this post is its illustrated
companion.

<!-- truncate -->

<Slides slug="2026-11-29-prior-informed-control" />

## What the figures show

- **Systems**: C″-robust ÷ each system in range, in distribution, with clean bearings and under
  the primary mismatch, over 500 test engagements.
- **By split**: the cut control, the regressor and the solve told the true manoeuvre times, each
  against C″-robust, on the six split and condition pairs.
- **By bound**: on the left, the cut control ÷ the regressor by thirds of the range bound; it
  wins where the bound is tight and loses where it is loose. On the right, the told-truth solve
  ÷ the same solve with the range and speed read-out; below 1 the read-out costs.

## Reproducing the figures

```bash
uv run python scripts/research/pic_charts.py --out-dir site/static/img/2026-11-29-prior-informed-control
```

The charts are built from the committed `decomp.json` files of `experiments/20261129-pic/`;
sidecars beside each SVG name the inputs' digests and the commit.

## Not achieved

- An answer to whether the regressor's gain is prior knowledge.
- A sound read-out for a range and speed prior.
- Separation of the cut control's segmenter, motion model and prior.
- Held-course targets; track plots; a range-profile figure.

## Next

- The owner's choice: three separating controls on a spent seed, then spec 040 with the cut
  control as a reference.
