# The AIS model on Danish and US real tracks

Outcome by the rule written beforehand: **holds up**.

## By split

| | US tracks (used days), every bearing | US tracks (used days), bearings lost | Danish tracks, every bearing | Danish tracks, bearings lost |
|---|---|---|---|---|
| engagements | 126 | 126 | 256 | 256 |
| model: 90% range band held the truth | 0.906 [0.869, 0.938] | 0.888 [0.845, 0.925] | 0.912 [0.890, 0.934] | 0.919 [0.898, 0.938] |
| model: 50% range band | 0.517 | 0.515 | 0.569 | 0.555 |
| model: median range error | 2.0% [1.6%, 2.7%] | 2.2% [1.7%, 2.9%] | 1.7% [1.4%, 2.0%] | 1.9% [1.6%, 2.2%] |
| search: median range error | 2.5% [1.7%, 3.9%] | 2.7% [2.2%, 4.1%] | 2.0% [1.8%, 2.4%] | 2.4% [2.1%, 2.8%] |
| search ÷ model, geometric mean | 1.263 [1.098, 1.458] | 1.223 [1.064, 1.404] | 1.303 [1.185, 1.426] | 1.254 [1.141, 1.382] |
| search ÷ model, median engagement | 1.143 | 1.117 | 1.299 | 1.216 |
| model better / twice as good / twice as bad | 0.60 / 0.25 / 0.09 | 0.58 / 0.25 / 0.10 | 0.65 / 0.29 / 0.11 | 0.60 / 0.26 / 0.11 |
| search's own 90% band | 0.655 [0.602, 0.710] | 0.693 [0.641, 0.743] | 0.670 [0.635, 0.704] | 0.687 [0.649, 0.721] |
| search + drift × 3 band | 0.860 | 0.860 | 0.921 | 0.916 |
| band half-width × ÷: model / search | 1.050 / 1.040 | 1.057 / 1.048 | 1.049 / 1.036 | 1.056 / 1.045 |
| model: 90% course band, speed band | 0.92, 0.92 | 0.92, 0.93 | 0.94, 0.92 | 0.94, 0.92 |

## The rule's readings

| condition | Danish band | US band | Danish − US | lead, Danish ÷ US | model error, Danish ÷ US | search error, Danish ÷ US | W1 | W2 | holds |
|---|---|---|---|---|---|---|---|---|---|
| bearings lost in ownship's turns (the display's default) | 0.919 [0.898, 0.938] | 0.888 [0.845, 0.925] | 0.030 [-0.012, 0.077] | 1.025 [0.868, 1.205] | 0.864 [0.599, 1.136] | 0.881 [0.561, 1.146] | False | False | True |
| every bearing | 0.912 [0.890, 0.934] | 0.906 [0.869, 0.938] | 0.006 [-0.033, 0.049] | 1.032 [0.867, 1.213] | 0.851 [0.586, 1.135] | 0.790 [0.499, 1.253] | False | False | True |

## The pools

| | real | realL | dk | dkL |
|---|---|---|---|---|
| classes | cargo 46, fishing 17, other 24, passenger 3, tanker 36 | cargo 46, fishing 17, other 24, passenger 3, tanker 36 | cargo 75, fishing 25, other 25, passenger 26, tanker 105 | cargo 75, fishing 25, other 25, passenger 26, tanker 105 |
| share with a derived manoeuvre | 0.41 | 0.41 | 0.34 | 0.34 |
| derived manoeuvres, mean | 1.11 | 1.11 | 0.64 | 0.64 |
| speed, m/s (quartiles) | 4.5 / 5.6 / 6.9 | 4.5 / 5.6 / 6.9 | 4.7 / 5.6 / 6.5 | 4.7 / 5.6 / 6.5 |
| course moved in all, degrees (quartiles) | 27 / 67 / 241 | 27 / 67 / 241 | 31 / 59 / 116 | 31 / 59 / 116 |
| net course change, degrees (quartiles) | 3 / 9 / 49 | 3 / 9 / 49 | 3 / 18 / 41 | 3 / 18 / 41 |
| mean range, km (quartiles) | 13.6 / 18.6 / 22.1 | 13.6 / 18.6 / 22.1 | 13.9 / 18.3 / 21.6 | 13.9 / 18.3 / 21.6 |

## By vessel class

| split | group | engagements | model band | model error | search error | search ÷ model |
|---|---|---|---|---|---|---|
| real | cargo | 46 | 0.942 | 1.2% | 1.1% | 1.063 |
| real | fishing | 17 | 0.821 | 3.1% | 5.1% | 1.655 |
| real | other | 24 | 0.959 | 3.0% | 5.8% | 1.646 |
| real | tanker | 36 | 0.863 | 1.8% | 2.3% | 1.085 |
| realL | cargo | 46 | 0.918 | 1.6% | 1.5% | 0.941 |
| realL | fishing | 17 | 0.849 | 2.9% | 4.5% | 1.499 |
| realL | other | 24 | 0.956 | 2.6% | 6.5% | 1.584 |
| realL | tanker | 36 | 0.814 | 2.6% | 2.9% | 1.263 |
| dk | cargo | 75 | 0.917 | 1.5% | 1.4% | 1.058 |
| dk | fishing | 25 | 0.873 | 2.5% | 3.2% | 1.675 |
| dk | other | 25 | 0.904 | 1.7% | 2.3% | 1.411 |
| dk | passenger | 26 | 0.905 | 3.1% | 5.0% | 1.334 |
| dk | tanker | 105 | 0.923 | 1.4% | 1.9% | 1.390 |
| dkL | cargo | 75 | 0.928 | 1.9% | 1.7% | 0.961 |
| dkL | fishing | 25 | 0.885 | 2.8% | 2.7% | 1.385 |
| dkL | other | 25 | 0.895 | 1.6% | 2.7% | 1.590 |
| dkL | passenger | 26 | 0.929 | 3.2% | 3.9% | 1.708 |
| dkL | tanker | 105 | 0.923 | 1.5% | 2.3% | 1.297 |

## By whether the period holds a derived manoeuvre

| split | group | engagements | model band | model error | search error | search ÷ model |
|---|---|---|---|---|---|---|
| real | a derived manoeuvre | 52 | 0.925 | 4.3% | 5.1% | 1.396 |
| real | none | 74 | 0.892 | 1.6% | 1.5% | 1.178 |
| realL | a derived manoeuvre | 52 | 0.906 | 4.9% | 7.1% | 1.340 |
| realL | none | 74 | 0.876 | 1.5% | 1.9% | 1.147 |
| dk | a derived manoeuvre | 86 | 0.899 | 2.4% | 3.1% | 1.384 |
| dk | none | 170 | 0.919 | 1.4% | 1.7% | 1.264 |
| dkL | a derived manoeuvre | 86 | 0.913 | 2.9% | 3.3% | 1.276 |
| dkL | none | 170 | 0.921 | 1.6% | 1.9% | 1.243 |
