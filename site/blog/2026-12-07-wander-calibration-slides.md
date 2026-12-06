---
title: "Slides: calibrating the wander twin"
date: 2026-12-07T13:00
tags: [slides, spec-052]
---

import Slides from "@site/src/components/Slides";

The calibrated twin (wander bank version 3 plus a manoeuvre plan fitted to real tracks) stands
in for real targets for `ctl` on a registered test: real ÷ twin 0.97 [0.84, 1.14] on 577 fresh
periods. The critical account is the [write-up](/blog/2026/12/07/wander-calibration). This post
is its illustrated companion.

<!-- truncate -->

<Slides slug="2026-12-07-wander-calibration" />

## What the figures show

- **Steps**: real ÷ twin in range for `ctl`, C″, the IMM and the EKF, for each twin tried on
  development periods and for the calibrated twin on the test. The shaded band is the
  registered [0.67, 1.5]. Points are geometric means, and bars are 95% day-bootstrap intervals.
- **Ranges**: course range over 15-minute windows by quantile, for real targets and for twins
  with the fitted manoeuvre plan and wander banks versions 2 and 3, on development days.

## Reproducing the figures

```bash
uv run python scripts/research/calib_charts.py --out-dir site/static/img/2026-12-07-wander-calibration
```

The sidecar beside each SVG names the records it reads, with their digests and the commit.

## Not achieved

- The EKF's twin: outside the band by 0.03, and harder than real in course and speed.
- A twin that matches period by period, or across thirds of the bound.
- A stable direction: validation read above 1, and the test at or below.
- Track plots of matched real and twin periods.

## Next

Later time-late simulation studies may score `ctl` on the calibrated twin beside Annex B. The
owner chooses what follows.
