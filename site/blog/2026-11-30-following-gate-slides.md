---
title: "Slides: a gate that follows the errors"
date: 2026-11-30T10:00
tags: [slides, spec-042]
---

import Slides from "@site/src/components/Slides";

Spec 042 gave the cut control a scan gate whose threshold follows the row's own estimate of the
bearing errors, and stopped at development: no setting met the line for a fresh seed. The deck
shows why. The critical account is the [write-up](/blog/2026/11/30/following-gate); this post is
its illustrated companion.

<!-- truncate -->

:::caution Under correction (2026-11-30)

Two reviewers have checked this draft. Its numbers reproduce. Its explanation of why the gate
fails under the two mixes is wrong: it is the untold bearing sd in those mixes, not their slow
bias. A second development step with an estimate of the error's size is in progress, and this
post will be rewritten when it is read. The corrected record is
`experiments/20261129-gc-dev/README.md`.

:::

<Slides slug="2026-11-30-following-gate" />

## What the figures show

- **Frontier**: one point per setting of the grid. Across: the worst range cost over six
  manoeuvring conditions, against the cut control. Up: the share of quiet targets given a false
  manoeuvre, the worse of the primary condition and the same mix without outliers. The square
  is spec 041's hardened control.
- **Sees**: how often each flag fires on quiet targets, by condition, with the 95th percentile
  of the scan's statistic above each group.
- **Told**: false manoeuvres on quiet targets by condition, for the hardened control, the
  selected gate, and a one-level gate given the condition (its best threshold within the 3%
  cost line).

All from spent seeds 321 and 375 pooled; development data, not a test.

## Reproducing the figures

```bash
uv run python scripts/research/gc_charts.py --out-dir site/static/img/2026-11-30-following-gate
```

The charts are built from `experiments/20261129-gc-dev/summary.json` only; sidecars beside each
SVG name its digest and the commit.

## Not achieved

- A setting worth a fresh seed: the stop rule fired.
- A way to see the slow bias from the bearings.
- Track plots: the study scores declarations and pooled errors and has no single-engagement
  figure.

## Next

The owner's choice: stop the real-time segmenter track and write it up as a whole
(recommended); or test the gate with an error budget given from outside; or take the grid's
trade points to a fresh seed.
