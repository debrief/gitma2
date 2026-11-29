---
title: "Slides: hardening the cut control on held course"
date: 2026-11-29T22:00
tags: [slides, spec-041]
---

import Slides from "@site/src/components/Slides";

Spec 041 made the cut control's declaration stricter and measured the trade: false manoeuvres on
quiet targets against accuracy on manoeuvring ones. The deck shows the development grid, the
fresh-seed result and what the review panel made of it. The critical account is the
[write-up](/blog/2026/11/29/harden-cut-control); this post is its illustrated companion.

<!-- truncate -->

<Slides slug="2026-11-29-harden-cut-control" />

## What the figures show

- **Held** (seed 375): the share of held-course engagements on which each system declares a
  false manoeuvre, by bearing-error condition.
- **Trade** (development, seed 321): one point per setting of margin, quiet probability and scan
  gate; false rate on held course under the primary condition against range error on manoeuvring
  targets relative to the unhardened control. The registered setting is marked.
- **Systems** (seed 375): each system's range error against the solve told the true manoeuvre
  times, clean and under the primary condition.

## Reproducing the figures

```bash
uv run python scripts/research/hc_charts.py --out-dir site/static/img/2026-11-29-harden-cut-control
```

The charts are built from committed JSON only (`experiments/20261129-hc/held.json`,
`man/summary.json` and `experiments/20261129-hc-dev/summary.json`); sidecars beside each SVG name
the inputs' digests and the commit.

## Not achieved

- A usable false-manoeuvre rate under the primary bearing-error condition (0.32).
- A test of the scan gate with a threshold that follows the error condition, of a short-window
  check at the declared manoeuvre, or of editing and the effective sd as switches.
- The cost of an estimate, and a cheaper variant that is characterised.
- Track plots: the study scores declarations and pooled errors and has no single-engagement
  figure.

## Next

The owner's choice: an adaptive gate with a declaration that always considers "no manoeuvre";
the joined-leg splitter as its own spec; or stop here.
