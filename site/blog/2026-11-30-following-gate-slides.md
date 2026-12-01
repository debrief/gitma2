---
title: "Slides: a gate that follows the errors"
date: 2026-11-30T10:00
tags: [slides, spec-042]
---

import Slides from "@site/src/components/Slides";

Spec 042 gave the cut control a scan gate whose threshold follows the row's own estimate of its
bearing errors. Two development steps on spent seeds both stopped short of the line for a fresh
seed, and a review between them corrected the cause. The critical account is the
[write-up](/blog/2026/11/30/following-gate); this post is its illustrated companion.

<!-- truncate -->

<Slides slug="2026-11-30-following-gate" />

## What the figures show

- **By sd**: quiet targets under the primary condition, grouped by the true bearing sd over the
  stated one: the share given a false manoeuvre by the cut control, the hardened control and the
  second step's gate. The true sd is the truth, used for this reading only.
- **Sees**: how often each of the row's estimates flags, by condition, with the 95th percentile
  of the scan's statistic on quiet targets above each group.
- **Held**: false manoeuvres on quiet targets by condition for the hardened control and the two
  steps' gates. The dotted line is the stop rule's.
- **Frontier**: one point per setting of the second step. Across: the worst range cost over
  seven manoeuvring conditions. Up: the worse of the two mixes' false rates. Dashed lines at 3%
  (selection) and 5% (decision).

All from spent seeds 321 and 375 pooled: development data, not a test.

## Reproducing the figures

```bash
uv run python scripts/research/gc_charts.py --out-dir site/static/img/2026-11-30-following-gate
```

The charts are built from `experiments/20261130-gc-dev2/summary.json` only; sidecars beside each
SVG name its digest and the commit.

## Not achieved

- A setting that met the line for a fresh seed, in either step.
- Any help under slow bias alone.
- My first explanation of the result, and two sentences of the second record, which reviewers
  corrected.
- An estimate of the error's size free of the bearing's own curvature.
- Track plots: the study scores declarations and pooled errors and has no single-engagement
  figure.

## Next

The owner's choice: two cheap checks on the spent seeds (recommended: the estimate taken on
residuals, and one search told the true sd and share); or stop the real-time segmenter track and
write it up as a whole; or overrule the stop rule and score the second gate on a fresh seed.
