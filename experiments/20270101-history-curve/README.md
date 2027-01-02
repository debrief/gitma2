# How much does more history buy? A free check before a multi-period model

Owner 2027-01-01, decision card "Longer history across periods": a model that reads several
time-late periods in a row. Before any build or spend, this check asks whether there is a gain to
be had. Development on used data; nothing registered, trained or spent; no seed.

- Script: `scripts/research/hist_curve.py` (`run`, `read`, `gaps`); rows in `rows/`.
- Systems: the AIS model retrained with lost bearings (checkpoint `605cb175…`, its own track) and
  the evidence search behind the fan display (its first candidate), run side by side in one job.
- Engagements: the 126 used real engagements of spec 052's validation days (`real`, `realL` with
  bearings lost in ownship turns; two hours each) and 125 engagements of 90 minutes or more of used
  seed 413 (`man2`, `man2L`; cut to their last 90 minutes).
- Scored rows: always the last 30 minutes, median |ln range ratio| per engagement; ratios are
  geometric means over engagements with a bootstrap interval.

## 1. History without gaps: the last H minutes of bearings

On real tracks the range error stops falling at about 90 minutes of history: error at 90 ÷ error
at 120 minutes is 0.95 [0.82, 1.08] for the model (1.03 [0.90, 1.17] with bearings lost) and 1.05
and 1.08 for the search. Going from 30 to 60 minutes halves it. Speed still gains a little from
the last half hour (1.13 to 1.15 for the model). The model's stated spread keeps narrowing
(0.041 to 0.036) while its error does not. On simulated targets 60 to 90 minutes still gives the
model 1.2 to 1.3; those engagements hold two ownship turns only and cannot be read further.

Reading: with contact held and an ownship turning every 20 to 40 minutes, two hours already
holds what the bearings give. A model that reads further back than two hours has little to gain
in range on real ships. This agrees with the classical long-engagement studies (spec 028: the
previous window as a prior gave about 1.10 on two-hour windows; spec 032: only at far range on
blind windows).


### real (126 engagements)

| system, quantity | 30 min | 60 min | 90 min | 120 min |
|---|---|---|---|---|
| model, median range error | 0.046 | 0.029 | 0.021 | 0.024 |
| model, range: error ÷ error at the longest | 2.17 [1.73, 2.70] | 1.27 [1.09, 1.47] | 0.95 [0.82, 1.08] | 1 |
| model, median course error | 2.954 | 1.498 | 1.263 | 1.261 |
| model, course: error ÷ error at the longest | 2.00 [1.69, 2.37] | 1.10 [0.99, 1.23] | 0.96 [0.89, 1.03] | 1 |
| model, median speed error | 0.734 | 0.368 | 0.247 | 0.236 |
| model, speed: error ÷ error at the longest | 2.79 [2.28, 3.37] | 1.53 [1.32, 1.79] | 1.15 [1.04, 1.27] | 1 |
| search, median range error | 0.074 | 0.040 | 0.038 | 0.039 |
| search, range: error ÷ error at the longest | 2.05 [1.61, 2.58] | 1.15 [0.95, 1.40] | 1.05 [0.89, 1.25] | 1 |
| search, median course error | 4.890 | 2.529 | 2.046 | 1.740 |
| search, course: error ÷ error at the longest | 2.79 [2.14, 3.67] | 1.31 [1.09, 1.58] | 1.05 [0.92, 1.20] | 1 |
| search, median speed error | 1.046 | 0.708 | 0.576 | 0.448 |
| search, speed: error ÷ error at the longest | 2.09 [1.62, 2.67] | 1.34 [1.05, 1.73] | 1.23 [1.01, 1.50] | 1 |
| ownship turns in the history, mean | 1.1 | 2.1 | 3.1 | 3.5 |
| model's stated sd of ln range, median | 0.104 | 0.050 | 0.041 | 0.036 |

### real, at most one ownship turn in the last hour (11 engagements)

| system, quantity | 30 min | 60 min | 90 min | 120 min |
|---|---|---|---|---|
| model, median range error | 0.045 | 0.029 | 0.012 | 0.024 |
| model, range: error ÷ error at the longest | 3.30 [1.00, 9.64] | 1.62 [0.90, 3.21] | 0.76 [0.42, 1.28] | 1 |
| model, median course error | 2.086 | 0.797 | 0.739 | 0.764 |
| model, course: error ÷ error at the longest | 2.41 [1.33, 4.31] | 1.01 [0.71, 1.41] | 0.93 [0.70, 1.20] | 1 |
| model, median speed error | 0.650 | 0.372 | 0.378 | 0.186 |
| model, speed: error ÷ error at the longest | 3.76 [1.68, 8.06] | 2.59 [1.67, 4.05] | 1.71 [1.31, 2.41] | 1 |
| search, median range error | 0.145 | 0.026 | 0.016 | 0.043 |
| search, range: error ÷ error at the longest | 5.34 [2.83, 9.67] | 0.76 [0.41, 1.43] | 0.91 [0.52, 1.53] | 1 |
| search, median course error | 6.441 | 0.819 | 0.844 | 1.189 |
| search, course: error ÷ error at the longest | 4.51 [1.86, 11.60] | 0.87 [0.49, 1.53] | 0.67 [0.41, 1.08] | 1 |
| search, median speed error | 0.573 | 0.488 | 0.324 | 0.391 |
| search, speed: error ÷ error at the longest | 1.76 [0.97, 3.30] | 0.98 [0.39, 2.66] | 1.07 [0.75, 1.57] | 1 |
| ownship turns in the history, mean | 0.5 | 1.0 | 2.6 | 3.0 |
| model's stated sd of ln range, median | 0.280 | 0.041 | 0.032 | 0.030 |

### realL (126 engagements)

| system, quantity | 30 min | 60 min | 90 min | 120 min |
|---|---|---|---|---|
| model, median range error | 0.057 | 0.034 | 0.030 | 0.029 |
| model, range: error ÷ error at the longest | 2.24 [1.81, 2.73] | 1.22 [1.06, 1.41] | 1.03 [0.90, 1.17] | 1 |
| model, median course error | 3.332 | 1.653 | 1.599 | 1.514 |
| model, course: error ÷ error at the longest | 1.88 [1.61, 2.20] | 1.08 [0.98, 1.19] | 0.98 [0.90, 1.05] | 1 |
| model, median speed error | 0.728 | 0.375 | 0.279 | 0.225 |
| model, speed: error ÷ error at the longest | 2.73 [2.19, 3.33] | 1.49 [1.26, 1.77] | 1.13 [1.01, 1.28] | 1 |
| search, median range error | 0.092 | 0.040 | 0.036 | 0.045 |
| search, range: error ÷ error at the longest | 2.54 [2.00, 3.23] | 1.16 [0.97, 1.37] | 1.08 [0.91, 1.28] | 1 |
| search, median course error | 7.250 | 2.823 | 1.938 | 1.736 |
| search, course: error ÷ error at the longest | 3.22 [2.41, 4.24] | 1.35 [1.07, 1.72] | 1.03 [0.87, 1.25] | 1 |
| search, median speed error | 1.383 | 0.751 | 0.604 | 0.473 |
| search, speed: error ÷ error at the longest | 2.14 [1.63, 2.81] | 1.48 [1.19, 1.87] | 1.27 [1.03, 1.54] | 1 |
| ownship turns in the history, mean | 1.1 | 2.1 | 3.1 | 3.5 |
| model's stated sd of ln range, median | 0.134 | 0.061 | 0.050 | 0.040 |

### realL, at most one ownship turn in the last hour (11 engagements)

| system, quantity | 30 min | 60 min | 90 min | 120 min |
|---|---|---|---|---|
| model, median range error | 0.091 | 0.028 | 0.017 | 0.020 |
| model, range: error ÷ error at the longest | 2.87 [1.23, 6.74] | 1.00 [0.55, 1.81] | 0.86 [0.61, 1.17] | 1 |
| model, median course error | 2.159 | 0.754 | 0.725 | 0.701 |
| model, course: error ÷ error at the longest | 2.39 [1.29, 4.40] | 0.92 [0.66, 1.27] | 0.84 [0.62, 1.10] | 1 |
| model, median speed error | 0.694 | 0.477 | 0.308 | 0.193 |
| model, speed: error ÷ error at the longest | 3.62 [2.27, 5.47] | 2.43 [1.64, 3.61] | 1.49 [0.96, 2.41] | 1 |
| search, median range error | 0.186 | 0.038 | 0.025 | 0.028 |
| search, range: error ÷ error at the longest | 7.58 [3.31, 18.11] | 1.48 [0.75, 2.72] | 1.27 [0.67, 2.59] | 1 |
| search, median course error | 6.152 | 0.990 | 0.943 | 0.691 |
| search, course: error ÷ error at the longest | 8.00 [3.36, 19.06] | 1.71 [0.89, 3.50] | 0.94 [0.57, 1.45] | 1 |
| search, median speed error | 1.142 | 0.888 | 0.549 | 0.493 |
| search, speed: error ÷ error at the longest | 1.92 [1.23, 2.77] | 1.95 [1.09, 3.70] | 1.28 [0.72, 2.39] | 1 |
| ownship turns in the history, mean | 0.5 | 1.0 | 2.6 | 3.0 |
| model's stated sd of ln range, median | 0.336 | 0.045 | 0.038 | 0.036 |

### man2 (125 engagements)

| system, quantity | 30 min | 60 min | 90 min |
|---|---|---|---|
| model, median range error | 0.280 | 0.060 | 0.047 |
| model, range: error ÷ error at the longest | 5.29 [4.22, 6.62] | 1.29 [1.10, 1.52] | 1 |
| model, median course error | 13.896 | 5.290 | 4.503 |
| model, course: error ÷ error at the longest | 2.95 [2.45, 3.53] | 1.05 [0.93, 1.17] | 1 |
| model, median speed error | 1.313 | 0.574 | 0.374 |
| model, speed: error ÷ error at the longest | 2.94 [2.31, 3.71] | 1.19 [1.03, 1.38] | 1 |
| search, median range error | 0.382 | 0.066 | 0.064 |
| search, range: error ÷ error at the longest | 5.13 [3.82, 6.97] | 1.03 [0.80, 1.34] | 1 |
| search, median course error | 19.393 | 4.476 | 4.706 |
| search, course: error ÷ error at the longest | 3.95 [2.83, 5.70] | 0.87 [0.65, 1.20] | 1 |
| search, median speed error | 1.739 | 0.510 | 0.480 |
| search, speed: error ÷ error at the longest | 4.10 [2.89, 5.88] | 1.26 [0.95, 1.63] | 1 |
| ownship turns in the history, mean | 0.0 | 1.9 | 2.0 |
| model's stated sd of ln range, median | 0.414 | 0.101 | 0.089 |

### man2, at most one ownship turn in the last hour (14 engagements)

| system, quantity | 30 min | 60 min | 90 min |
|---|---|---|---|
| model, median range error | 0.281 | 0.123 | 0.086 |
| model, range: error ÷ error at the longest | 4.19 [2.23, 8.18] | 1.48 [1.02, 2.11] | 1 |
| model, median course error | 12.376 | 9.387 | 9.010 |
| model, course: error ÷ error at the longest | 1.79 [1.25, 2.58] | 1.03 [0.75, 1.37] | 1 |
| model, median speed error | 1.179 | 0.889 | 0.465 |
| model, speed: error ÷ error at the longest | 1.94 [1.05, 3.46] | 1.50 [1.07, 2.24] | 1 |
| search, median range error | 0.324 | 0.248 | 0.130 |
| search, range: error ÷ error at the longest | 1.91 [1.08, 3.23] | 1.62 [0.79, 2.93] | 1 |
| search, median course error | 14.629 | 8.383 | 12.111 |
| search, course: error ÷ error at the longest | 1.37 [0.82, 2.24] | 0.90 [0.41, 1.77] | 1 |
| search, median speed error | 1.282 | 1.516 | 1.016 |
| search, speed: error ÷ error at the longest | 1.49 [0.69, 3.28] | 1.84 [1.13, 2.99] | 1 |
| ownship turns in the history, mean | 0.0 | 0.9 | 2.0 |
| model's stated sd of ln range, median | 0.336 | 0.215 | 0.116 |

### man2L (125 engagements)

| system, quantity | 30 min | 60 min | 90 min |
|---|---|---|---|
| model, median range error | 0.280 | 0.075 | 0.061 |
| model, range: error ÷ error at the longest | 4.34 [3.43, 5.50] | 1.21 [1.02, 1.45] | 1 |
| model, median course error | 13.954 | 6.076 | 5.842 |
| model, course: error ÷ error at the longest | 2.80 [2.33, 3.35] | 1.11 [0.97, 1.28] | 1 |
| model, median speed error | 1.313 | 0.618 | 0.484 |
| model, speed: error ÷ error at the longest | 2.50 [1.99, 3.08] | 1.16 [0.98, 1.35] | 1 |
| search, median range error | 0.385 | 0.097 | 0.081 |
| search, range: error ÷ error at the longest | 4.25 [3.18, 5.71] | 1.20 [0.88, 1.60] | 1 |
| search, median course error | 21.733 | 6.556 | 7.184 |
| search, course: error ÷ error at the longest | 2.93 [2.10, 4.06] | 1.01 [0.76, 1.37] | 1 |
| search, median speed error | 1.739 | 0.884 | 0.583 |
| search, speed: error ÷ error at the longest | 3.41 [2.51, 4.54] | 1.38 [1.02, 1.96] | 1 |
| ownship turns in the history, mean | 0.0 | 1.9 | 2.0 |
| model's stated sd of ln range, median | 0.414 | 0.133 | 0.113 |

### man2L, at most one ownship turn in the last hour (14 engagements)

| system, quantity | 30 min | 60 min | 90 min |
|---|---|---|---|
| model, median range error | 0.281 | 0.124 | 0.056 |
| model, range: error ÷ error at the longest | 4.35 [2.27, 8.11] | 1.57 [0.86, 2.85] | 1 |
| model, median course error | 12.376 | 8.390 | 8.058 |
| model, course: error ÷ error at the longest | 1.77 [1.12, 2.75] | 1.11 [0.73, 1.70] | 1 |
| model, median speed error | 1.179 | 0.794 | 0.543 |
| model, speed: error ÷ error at the longest | 2.16 [1.07, 4.10] | 1.23 [0.59, 2.55] | 1 |
| search, median range error | 0.324 | 0.263 | 0.222 |
| search, range: error ÷ error at the longest | 1.83 [0.70, 4.55] | 1.62 [0.80, 3.44] | 1 |
| search, median course error | 14.629 | 12.877 | 15.491 |
| search, course: error ÷ error at the longest | 1.18 [0.51, 2.46] | 0.97 [0.43, 2.07] | 1 |
| search, median speed error | 1.282 | 1.301 | 0.695 |
| search, speed: error ÷ error at the longest | 1.83 [0.64, 4.10] | 1.82 [1.12, 2.95] | 1 |
| ownship turns in the history, mean | 0.0 | 0.9 | 2.0 |
| model's stated sd of ln range, median | 0.336 | 0.249 | 0.142 |

## 2. Two short periods joined across a gap

The first and the last half hour of each engagement, the bearings between them lost (a gap of 60
minutes on real tracks, 30 on simulated), read as one period. "Alone" is the last half hour only;
"every bearing" is the whole engagement.


### real (126 engagements)

| system | alone | joined across the gap | every bearing | alone ÷ joined | joined ÷ every bearing |
|---|---|---|---|---|---|
| model, range | 0.046 | 0.085 | 0.024 | 0.63 [0.52, 0.75] | 3.46 [2.72, 4.40] |
| search, range | 0.074 | 0.049 | 0.039 | 1.52 [1.23, 1.86] | 1.35 [1.09, 1.68] |

Joined: search ÷ model 0.63 [0.49, 0.81]

### realL (126 engagements)

| system | alone | joined across the gap | every bearing | alone ÷ joined | joined ÷ every bearing |
|---|---|---|---|---|---|
| model, range | 0.057 | 0.099 | 0.029 | 0.64 [0.53, 0.78] | 3.48 [2.77, 4.37] |
| search, range | 0.092 | 0.062 | 0.045 | 1.50 [1.22, 1.88] | 1.69 [1.35, 2.12] |

Joined: search ÷ model 0.68 [0.53, 0.87]

### man2 (125 engagements)

| system | alone | joined across the gap | every bearing | alone ÷ joined | joined ÷ every bearing |
|---|---|---|---|---|---|
| model, range | 0.280 | 0.195 | 0.047 | 1.40 [1.14, 1.72] | 3.78 [3.05, 4.70] |
| search, range | 0.382 | 0.283 | 0.064 | 1.57 [1.17, 2.15] | 3.26 [2.45, 4.35] |

Joined: search ÷ model 1.15 [0.86, 1.56]

### man2L (125 engagements)

| system | alone | joined across the gap | every bearing | alone ÷ joined | joined ÷ every bearing |
|---|---|---|---|---|---|
| model, range | 0.280 | 0.197 | 0.061 | 1.36 [1.12, 1.64] | 3.18 [2.59, 3.99] |
| search, range | 0.385 | 0.283 | 0.081 | 1.60 [1.17, 2.16] | 2.66 [1.96, 3.62] |

Joined: search ÷ model 1.12 [0.85, 1.51]

Reading:

- The information is there on real ships: joining gives the search 1.5 (7.4% to 4.9% median range
  error; 9.2% to 6.2% with bearings lost). A tail as well as a shift: median per-engagement ratio
  1.2 to 1.3, twice as good in a third, twice as bad in about 15%.
- Today's model cannot use it. Given the gap it is worse than reading the last half hour alone
  (0.63; 4.6% to 8.5%) and 3.5 times worse than with every bearing: it was trained with gaps of a
  turn plus one to three minutes, never an hour.
- Best available today for this case on real tracks: the model on the last period alone (4.6%)
  or the search joined (4.9%), level. With every bearing the model reads 2.4%. A model trained
  with long gaps has the room between: if it kept the search's relation of joined to every
  bearing (1.35 to 1.7), about 3.2 to 4.1% clean, against 4.6 to 4.9% today.
- On simulated targets joining helps both (1.3 to 1.6) and the two are level.

## What it does not show

- One checkpoint, used engagements, development. The real engagements' ownship keeps range on the
  true target (spec 049's engagement), as in every earlier read on them.
- One gap layout (30 / 60 / 30 minutes; 30 / 30 / 30 simulated). Shorter periods, longer gaps and
  three periods were not run.
- The search's first candidate, not the display's tuned choice; `ctl` and spec 025's joint solve
  were not run.
- Whether training closes the gap is the experiment, not this check.
- Simulated engagements here have no ownship turn in their last half hour, so "alone" there is
  nearly blind by construction.

## Recommendation

Not a longer window. Fine-tune the same model, in its two-hour window, on a mix that also loses
long blocks of bearings (several periods of one target with gaps of 5 to 60 minutes), with a pass
mark written first. No new architecture; the size of the run that repaired the short gaps
(16,000 updates, about $3 on a T4).
