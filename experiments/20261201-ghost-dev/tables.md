# Ghost study on spent seed 341: generated tables

## A1. Ghosts in the arc model (Annex B split, ordinals 0 to 39; `scripts/research/ghost_arc_summary.py`)

37 periods with at least one ownship turn. Median [quartiles] over periods.

| Range scale λ | Ghost on noise-free bearings: cost | Ghost: bearings' cost − truth's | Ghost: log prior − truth's | Ghost: log posterior − truth's | Same manoeuvres: cost − truth's | Same manoeuvres: log posterior − truth's | Same manoeuvres: range factor reached |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0.5 | 0.4 [0.1, 3.1] | 4.0 [-1.3, 10.7] | -43.3 [-48.5, -34.2] | -46.5 [-53.7, -35.7] | 441.0 [105.1, 2205.7] | -220.6 [-1148.4, -49.7] | 0.51 |
| 0.6 | 0.2 [0.0, 1.1] | 2.0 [-1.2, 9.7] | -43.1 [-47.4, -26.4] | -43.7 [-50.0, -32.6] | 196.6 [42.6, 780.8] | -102.3 [-392.3, -27.7] | 0.61 |
| 0.7 | 0.1 [0.0, 0.6] | 1.7 [-1.3, 4.3] | -42.5 [-47.9, -26.3] | -40.8 [-48.3, -31.1] | 95.0 [15.2, 322.0] | -49.4 [-161.7, -7.4] | 0.71 |
| 0.8 | 0.0 [0.0, 0.2] | 1.3 [-1.0, 3.2] | -43.8 [-47.7, -22.4] | -42.4 [-49.8, -31.4] | 25.7 [6.8, 75.0] | -11.3 [-39.8, -1.3] | 0.80 |
| 0.9 | 0.0 [0.0, 0.0] | 1.0 [-0.7, 2.6] | -43.8 [-53.0, -35.2] | -45.8 [-52.6, -33.7] | 6.1 [0.5, 13.7] | -2.2 [-9.4, -0.2] | 0.90 |
| 1 | 0.0 [0.0, 0.0] | 2.8 [0.7, 6.8] | -60.9 [-75.2, -43.1] | -63.5 [-77.1, -44.1] | 0.2 [0.0, 0.7] | -0.1 [-0.8, 0.0] | 1.00 |
| 1.1 | 0.0 [0.0, 0.0] | 2.3 [0.2, 3.4] | -46.3 [-54.2, -29.7] | -48.8 [-54.3, -35.9] | 5.2 [1.4, 10.4] | -3.7 [-6.4, -1.3] | 1.10 |
| 1.25 | 0.1 [0.0, 0.8] | 0.9 [-0.1, 4.5] | -42.6 [-50.3, -31.3] | -45.8 [-52.3, -31.4] | 21.2 [6.7, 49.0] | -14.2 [-24.2, -4.4] | 1.24 |
| 1.5 | 0.8 [0.1, 3.6] | 2.2 [-0.1, 9.1] | -47.1 [-63.1, -40.3] | -46.7 [-71.4, -41.8] | 64.8 [12.2, 186.4] | -40.3 [-98.0, -9.0] | 1.49 |
| 2 | 8.2 [1.7, 36.0] | 11.4 [0.7, 30.0] | -67.9 [-158.9, -37.1] | -82.9 [-185.4, -46.0] | 136.7 [44.5, 444.6] | -97.7 [-228.0, -44.3] | 1.99 |

Log posterior per extra manoeuvre at λ = 0.7: -22.5 [-26.5, -20.3] (36 periods).

## A2. Audit of declared histories (`scripts/research/ghost_audit_summary.py`)

### audit-man2 (400 periods)

| Quantity | Value |
| --- | --- |
| Declared history right (every manoeuvre paired within 120 s) | 212 of 400 (0.53) |
| Periods with an invented manoeuvre | 64 |
| Invented manoeuvres | 80 |
| ... within 120 s of an ownship turn | 19 (0.24) |
| ... expected by chance (each period's share of time near a turn) | 14.4 (0.18); z = 1.4 |
| True manoeuvres within 120 s of an ownship turn | 138 of 774 (0.18) |
| Missed manoeuvres within 120 s of an ownship turn | 46 of 239 (0.19) |
| abs log range factor, right histories: median [quartiles] | 0.03 [0.01, 0.07] |
| abs log range factor, wrong histories | 0.07 [0.02, 0.19] |
| abs log range factor, periods with an invented manoeuvre at an ownship turn | 0.16 [0.06, 0.27] |
| abs log range factor, periods with invented manoeuvres elsewhere only | 0.09 [0.04, 0.23] |
| Spread of the range factor along the period over its size (0 for an exact ghost), wrong histories | 0.75 [0.34, 1.89] |
| ... periods with an invented manoeuvre at an ownship turn | 0.52 [0.33, 1.07] |
| Invented at an ownship turn: cosine between its velocity step and the ghost's (1 − λ)Δv_O | 0.05 [-0.32, 0.75]; 7 of 19 above 0.7, 1 below −0.7 |
| ... its size over the ghost's | 2.07 [0.84, 7.39] |

| Ownship turns in the period | Periods | Median abs log range error | History right | Invented manoeuvres a period |
| --- | --- | --- | --- | --- |
| 0 | 38 | 0.549 | 0.66 | 0.05 |
| 1 | 32 | 0.167 | 0.44 | 0.09 |
| 2 | 330 | 0.035 | 0.52 | 0.23 |

Periods with the ghost's signature (an invented manoeuvre at an ownship turn, cosine above 0.7): 6 of 400; they carry 0.04 of the summed abs log range error.

### audit-shift (400 periods)

| Quantity | Value |
| --- | --- |
| Declared history right (every manoeuvre paired within 120 s) | 79 of 400 (0.20) |
| Periods with an invented manoeuvre | 131 |
| Invented manoeuvres | 183 |
| ... within 120 s of an ownship turn | 50 (0.27) |
| ... expected by chance (each period's share of time near a turn) | 33.2 (0.18); z = 3.3 |
| True manoeuvres within 120 s of an ownship turn | 230 of 1258 (0.18) |
| Missed manoeuvres within 120 s of an ownship turn | 140 of 666 (0.21) |
| abs log range factor, right histories: median [quartiles] | 0.04 [0.01, 0.16] |
| abs log range factor, wrong histories | 0.11 [0.04, 0.23] |
| abs log range factor, periods with an invented manoeuvre at an ownship turn | 0.19 [0.10, 0.32] |
| abs log range factor, periods with invented manoeuvres elsewhere only | 0.09 [0.04, 0.29] |
| Spread of the range factor along the period over its size (0 for an exact ghost), wrong histories | 0.88 [0.33, 2.11] |
| ... periods with an invented manoeuvre at an ownship turn | 0.66 [0.32, 1.50] |
| Invented at an ownship turn: cosine between its velocity step and the ghost's (1 − λ)Δv_O | 0.82 [0.35, 0.96]; 31 of 50 above 0.7, 3 below −0.7 |
| ... its size over the ghost's | 1.63 [0.98, 2.88] |

| Ownship turns in the period | Periods | Median abs log range error | History right | Invented manoeuvres a period |
| --- | --- | --- | --- | --- |
| 0 | 38 | 0.649 | 0.32 | 0.11 |
| 1 | 32 | 0.188 | 0.31 | 0.16 |
| 2 | 330 | 0.094 | 0.17 | 0.53 |

Periods with the ghost's signature (an invented manoeuvre at an ownship turn, cosine above 0.7): 30 of 400; they carry 0.11 of the summed abs log range error.

### audit-quiet (300 periods)

| Quantity | Value |
| --- | --- |
| Declared history right (every manoeuvre paired within 120 s) | 277 of 300 (0.92) |
| Periods with an invented manoeuvre | 23 |
| Invented manoeuvres | 32 |
| ... within 120 s of an ownship turn | 8 (0.25) |
| ... expected by chance (each period's share of time near a turn) | 5.6 (0.17); z = 1.1 |
| True manoeuvres within 120 s of an ownship turn | 0 of 1 (0.00) |
| Missed manoeuvres within 120 s of an ownship turn | 0 of 0 (0.00) |
| abs log range factor, right histories: median [quartiles] | 0.02 [0.01, 0.05] |
| abs log range factor, wrong histories | 0.04 [0.01, 0.11] |
| abs log range factor, periods with an invented manoeuvre at an ownship turn | 0.05 [0.04, 0.13] |
| abs log range factor, periods with invented manoeuvres elsewhere only | 0.01 [0.01, 0.09] |
| Spread of the range factor along the period over its size (0 for an exact ghost), wrong histories | 0.95 [0.38, 1.27] |
| ... periods with an invented manoeuvre at an ownship turn | 0.88 [0.61, 1.76] |
| Invented at an ownship turn: cosine between its velocity step and the ghost's (1 − λ)Δv_O | 0.44 [0.10, 0.72]; 3 of 8 above 0.7, 1 below −0.7 |
| ... its size over the ghost's | 1.49 [1.15, 2.88] |

| Ownship turns in the period | Periods | Median abs log range error | History right | Invented manoeuvres a period |
| --- | --- | --- | --- | --- |
| 0 | 30 | 0.585 | 0.97 | 0.03 |
| 1 | 25 | 0.104 | 0.96 | 0.04 |
| 2 | 245 | 0.014 | 0.91 | 0.12 |

Periods with the ghost's signature (an invented manoeuvre at an ownship turn, cosine above 0.7): 3 of 300; they carry 0.02 of the summed abs log range error.

### audit-quiet-search3 (300 periods)

| Quantity | Value |
| --- | --- |
| Declared history right (every manoeuvre paired within 120 s) | 154 of 300 (0.51) |
| Periods with an invented manoeuvre | 146 |
| Invented manoeuvres | 174 |
| ... within 120 s of an ownship turn | 40 (0.23) |
| ... expected by chance (each period's share of time near a turn) | 30.4 (0.17); z = 2.0 |
| True manoeuvres within 120 s of an ownship turn | 0 of 1 (0.00) |
| Missed manoeuvres within 120 s of an ownship turn | 0 of 0 (0.00) |
| abs log range factor, right histories: median [quartiles] | 0.02 [0.01, 0.10] |
| abs log range factor, wrong histories | 0.04 [0.01, 0.09] |
| abs log range factor, periods with an invented manoeuvre at an ownship turn | 0.05 [0.02, 0.11] |
| abs log range factor, periods with invented manoeuvres elsewhere only | 0.03 [0.01, 0.08] |
| Spread of the range factor along the period over its size (0 for an exact ghost), wrong histories | 0.76 [0.30, 1.74] |
| ... periods with an invented manoeuvre at an ownship turn | 0.73 [0.41, 1.55] |
| Invented at an ownship turn: cosine between its velocity step and the ghost's (1 − λ)Δv_O | 0.49 [0.11, 0.80]; 13 of 40 above 0.7, 0 below −0.7 |
| ... its size over the ghost's | 2.22 [1.18, 7.21] |

| Ownship turns in the period | Periods | Median abs log range error | History right | Invented manoeuvres a period |
| --- | --- | --- | --- | --- |
| 0 | 30 | 0.568 | 0.87 | 0.13 |
| 1 | 25 | 0.116 | 0.84 | 0.16 |
| 2 | 245 | 0.025 | 0.44 | 0.68 |

Periods with the ghost's signature (an invented manoeuvre at an ownship turn, cosine above 0.7): 13 of 300; they carry 0.04 of the summed abs log range error.

