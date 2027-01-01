# The AIS model on Danish and US real tracks

Outcome by the rule written beforehand: **holds up**.

## By split

| | US tracks (used days), every bearing | US tracks (used days), bearings lost | Danish tracks, every bearing | Danish tracks, bearings lost |
|---|---|---|---|---|
| engagements | 126 | 126 | 256 | 256 |
| model: 90% range band held the truth | 0.906 [0.869, 0.938] | 0.888 [0.845, 0.925] | 0.912 [0.890, 0.934] | 0.919 [0.898, 0.938] |
| model: 50% range band | 0.517 | 0.515 | 0.569 | 0.555 |
| model: median range error | 2.0% [1.6%, 2.7%] | 2.2% [1.7%, 2.9%] | 1.7% [1.4%, 2.0%] | 1.9% [1.6%, 2.2%] |
| search: median range error | 2.8% [1.9%, 3.8%] | 2.9% [1.9%, 3.9%] | 2.1% [1.7%, 2.3%] | 2.3% [2.1%, 2.7%] |
| search ÷ model, geometric mean | 1.248 [1.092, 1.433] | 1.116 [0.968, 1.276] | 1.266 [1.154, 1.389] | 1.218 [1.107, 1.344] |
| search ÷ model, median engagement | 1.169 | 1.047 | 1.234 | 1.212 |
| model better / twice as good / twice as bad | 0.58 / 0.23 / 0.10 | 0.52 / 0.21 / 0.11 | 0.64 / 0.25 / 0.10 | 0.60 / 0.26 / 0.14 |
| search's own 90% band | 0.656 [0.604, 0.708] | 0.691 [0.640, 0.740] | 0.677 [0.642, 0.713] | 0.698 [0.664, 0.732] |
| search + drift × 3 band | 0.871 | 0.856 | 0.919 | 0.916 |
| band half-width × ÷: model / search | 1.050 / 1.040 | 1.057 / 1.046 | 1.049 / 1.036 | 1.056 / 1.045 |
| model: 90% course band, speed band | 0.92, 0.92 | 0.92, 0.93 | 0.94, 0.92 | 0.94, 0.92 |

## The rule's readings

| condition | Danish band | US band | Danish − US | lead, Danish ÷ US | model error, Danish ÷ US | search error, Danish ÷ US | W1 | W2 | holds |
|---|---|---|---|---|---|---|---|---|---|
| bearings lost in ownship's turns (the display's default) | 0.919 [0.898, 0.938] | 0.888 [0.845, 0.925] | 0.030 [-0.012, 0.077] | 1.091 [0.923, 1.297] | 0.864 [0.599, 1.136] | 0.814 [0.591, 1.242] | False | False | True |
| every bearing | 0.912 [0.890, 0.934] | 0.906 [0.869, 0.938] | 0.006 [-0.033, 0.049] | 1.014 [0.863, 1.190] | 0.851 [0.586, 1.135] | 0.746 [0.481, 1.103] | False | False | True |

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
| real | cargo | 46 | 0.942 | 1.2% | 1.1% | 1.073 |
| real | fishing | 17 | 0.821 | 3.1% | 4.8% | 1.448 |
| real | other | 24 | 0.959 | 3.0% | 5.8% | 1.580 |
| real | tanker | 36 | 0.863 | 1.8% | 2.8% | 1.168 |
| realL | cargo | 46 | 0.918 | 1.6% | 1.3% | 0.863 |
| realL | fishing | 17 | 0.849 | 2.9% | 4.1% | 1.360 |
| realL | other | 24 | 0.956 | 2.6% | 5.4% | 1.395 |
| realL | tanker | 36 | 0.814 | 2.6% | 2.6% | 1.168 |
| dk | cargo | 75 | 0.917 | 1.5% | 1.5% | 1.015 |
| dk | fishing | 25 | 0.873 | 2.5% | 3.3% | 1.632 |
| dk | other | 25 | 0.904 | 1.7% | 2.3% | 1.405 |
| dk | passenger | 26 | 0.905 | 3.1% | 5.3% | 1.404 |
| dk | tanker | 105 | 0.923 | 1.4% | 2.0% | 1.326 |
| dkL | cargo | 75 | 0.928 | 1.9% | 2.0% | 0.907 |
| dkL | fishing | 25 | 0.885 | 2.8% | 2.7% | 1.374 |
| dkL | other | 25 | 0.895 | 1.6% | 3.1% | 1.522 |
| dkL | passenger | 26 | 0.929 | 3.2% | 4.3% | 1.750 |
| dkL | tanker | 105 | 0.923 | 1.5% | 2.2% | 1.267 |

## By whether the period holds a derived manoeuvre

| split | group | engagements | model band | model error | search error | search ÷ model |
|---|---|---|---|---|---|---|
| real | a derived manoeuvre | 52 | 0.925 | 4.3% | 5.5% | 1.341 |
| real | none | 74 | 0.892 | 1.6% | 1.5% | 1.187 |
| realL | a derived manoeuvre | 52 | 0.906 | 4.9% | 7.3% | 1.184 |
| realL | none | 74 | 0.876 | 1.5% | 1.6% | 1.071 |
| dk | a derived manoeuvre | 86 | 0.899 | 2.4% | 2.7% | 1.356 |
| dk | none | 170 | 0.919 | 1.4% | 1.7% | 1.222 |
| dkL | a derived manoeuvre | 86 | 0.913 | 2.9% | 3.4% | 1.241 |
| dkL | none | 170 | 0.921 | 1.6% | 2.0% | 1.207 |
