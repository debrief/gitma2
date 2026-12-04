---
title: "Slides: the time-late programme, steps a to d"
date: 2026-12-02T15:30
tags: [slides, spec-048]
---

import Slides from "@site/src/components/Slides";

Specs 044 to 047 in one deck: four ways to improve the standing time-late control, what each
found, and why `ctl` stands unchanged. The critical account is the
[write-up](/blog/2026/12/02/time-late-programme); this post is its illustrated companion.

<!-- truncate -->

<Slides slug="2026-12-02-time-late-programme" />

## What the figures show

- **Forest**: each challenger of steps (a), (b) and (d) against what it had to beat, in range,
  as standing ÷ challenger with period-bootstrap intervals. All development, on spent seed 341.
- **Coverage**: spec 046's stated 90% intervals on its test seed 381, by split and quantity,
  against the registered band. Annex B decided; the other splits were reported.

## Reproducing the figures

```bash
uv run python scripts/research/tl_programme_synthesis.py
```

```bash
uv run python scripts/research/tl_programme_charts.py --out-dir site/static/img/2026-12-02-time-late-programme
```

The first command reads the committed records of specs 044 to 047 into
`experiments/20261202-tl-programme/`. The second draws the figures from that summary; sidecars
beside each SVG name its digest and the commit.

## Not achieved

No step changed `ctl`, and nothing new is fit to show an operator. Only step (c) is a test
result; the rest is development at 42 to 48 periods a split.
