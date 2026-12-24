# Drifting bearing errors and the leg splitter: development readings

## man2-corr: 80 periods

| errors treated as | acted on | told: range % | splitter: range % | course ° | found | invented | periods given a turn | detectable found | others found |
|---|---|---|---|---|---|---|---|---|---|
| plain | 0.00 | 10.3 | 16.7 | 12.7 | 75 of 137 | 92 | 0.97 | 71 of 109 | 4 of 28 |
| wide | 1.00 | 9.3 | 12.5 | 7.5 | 69 of 137 | 18 | 0.70 | 52 of 68 | 17 of 69 |
| white | 1.00 | 8.1 | 10.6 | 8.9 | 75 of 137 | 19 | 0.75 | 61 of 75 | 14 of 62 |
| oracle | 1.00 | 8.6 | 11.3 | 8.4 | 79 of 137 | 14 | 0.75 | 60 of 69 | 19 of 68 |

| first ÷ second (above 1: the second is better) | range | median | better / 2x better / 2x worse | course | speed |
|---|---|---|---|---|---|
| told: wide / white | 1.04 [0.913, 1.220] | 1.00 | 0.51 / 0.04 / 0.04 | 1.06 [0.924, 1.216] | 1.02 [0.846, 1.247] |
| system: wide / white | 1.08 [0.902, 1.324] | 1.00 | 0.51 / 0.15 / 0.14 | 1.14 [0.879, 1.497] | 1.03 [0.839, 1.293] |
| told: wide / oracle | 1.07 [0.923, 1.232] | 1.00 | 0.51 / 0.10 / 0.05 | 1.08 [0.933, 1.239] | 1.06 [0.905, 1.260] |
| system: wide / oracle | 0.99 [0.835, 1.188] | 1.01 | 0.51 / 0.11 / 0.14 | 1.07 [0.828, 1.395] | 1.00 [0.830, 1.217] |
| told: plain / wide | 1.03 [0.962, 1.098] | 1.01 | 0.62 / 0.00 / 0.05 | 1.05 [0.967, 1.153] | 1.14 [0.988, 1.335] |
| system: plain / wide | 1.33 [1.058, 1.693] | 1.10 | 0.55 / 0.31 / 0.15 | 1.67 [1.189, 2.362] | 1.35 [0.999, 1.846] |
| told: white / oracle | 1.02 [0.933, 1.137] | 1.01 | 0.56 / 0.04 / 0.04 | 1.01 [0.918, 1.113] | 1.05 [0.893, 1.219] |
| system: white / oracle | 0.92 [0.831, 1.010] | 1.00 | 0.50 / 0.03 / 0.11 | 0.93 [0.809, 1.063] | 0.97 [0.820, 1.131] |

## man2: 80 periods

| errors treated as | acted on | told: range % | splitter: range % | course ° | found | invented | periods given a turn | detectable found | others found |
|---|---|---|---|---|---|---|---|---|---|
| plain | 0.00 | 3.2 | 3.8 | 2.3 | 101 of 137 | 9 | 0.88 | 96 of 104 | 5 of 33 |
| wide | 0.07 | 3.2 | 3.8 | 2.3 | 101 of 137 | 9 | 0.88 | 96 of 104 | 5 of 33 |
| white | 0.07 | 3.2 | 3.8 | 2.3 | 101 of 137 | 9 | 0.88 | 96 of 104 | 5 of 33 |

| first ÷ second (above 1: the second is better) | range | median | better / 2x better / 2x worse | course | speed |
|---|---|---|---|---|---|
| told: wide / white | 0.99 [0.968, 1.007] | 1.00 | 0.01 / 0.00 / 0.00 | 1.02 [0.976, 1.079] | 1.02 [0.986, 1.085] |
| system: wide / white | 0.99 [0.982, 1.001] | 1.00 | 0.01 / 0.00 / 0.00 | 0.99 [0.983, 1.004] | 0.99 [0.979, 1.003] |
| told: plain / wide | 1.02 [1.000, 1.047] | 1.00 | 0.05 / 0.01 / 0.00 | 1.01 [0.932, 1.086] | 0.99 [0.960, 1.009] |
| system: plain / wide | 1.00 [1.000, 1.009] | 1.00 | 0.05 / 0.00 / 0.00 | 0.97 [0.890, 1.010] | 1.00 [0.988, 1.009] |

## man2A: 40 periods

| errors treated as | acted on | told: range % | splitter: range % | course ° | found | invented | periods given a turn | detectable found | others found |
|---|---|---|---|---|---|---|---|---|---|
| plain | 0.00 | 11.7 | 17.3 | 16.8 | 33 of 63 | 59 | 0.95 | 30 of 50 | 3 of 13 |
| wide | 0.80 | 12.6 | 11.9 | 12.5 | 32 of 63 | 24 | 0.78 | 22 of 29 | 10 of 34 |
| white | 0.80 | 12.1 | 14.7 | 12.4 | 33 of 63 | 23 | 0.80 | 24 of 34 | 9 of 29 |
| oracle | 1.00 | 11.4 | 13.7 | 10.8 | 33 of 63 | 10 | 0.72 | 20 of 24 | 13 of 39 |

| first ÷ second (above 1: the second is better) | range | median | better / 2x better / 2x worse | course | speed |
|---|---|---|---|---|---|
| told: wide / white | 1.08 [0.977, 1.207] | 1.00 | 0.50 / 0.05 / 0.00 | 0.97 [0.854, 1.124] | 0.96 [0.798, 1.184] |
| system: wide / white | 0.85 [0.695, 1.034] | 1.00 | 0.38 / 0.03 / 0.12 | 0.98 [0.758, 1.328] | 0.90 [0.741, 1.087] |
| told: wide / oracle | 1.25 [1.081, 1.455] | 1.14 | 0.72 / 0.15 / 0.03 | 0.99 [0.865, 1.119] | 1.06 [0.826, 1.434] |
| system: wide / oracle | 0.90 [0.698, 1.204] | 0.98 | 0.47 / 0.05 / 0.15 | 1.35 [0.853, 2.272] | 1.06 [0.809, 1.425] |
| told: plain / wide | 0.88 [0.712, 1.017] | 1.00 | 0.30 / 0.00 / 0.05 | 0.89 [0.760, 1.023] | 0.77 [0.563, 0.994] |
| system: plain / wide | 1.45 [1.080, 1.952] | 1.01 | 0.57 / 0.20 / 0.07 | 1.56 [1.066, 2.260] | 1.39 [0.905, 2.113] |
| told: white / oracle | 1.16 [0.991, 1.358] | 1.07 | 0.65 / 0.05 / 0.03 | 1.01 [0.882, 1.158] | 1.10 [0.872, 1.421] |
| system: white / oracle | 1.05 [0.855, 1.359] | 0.98 | 0.47 / 0.07 / 0.07 | 1.38 [0.933, 2.128] | 1.18 [0.972, 1.470] |

## quiet-corr: 80 periods

| errors treated as | acted on | told: range % | splitter: range % | course ° | found | invented | periods given a turn | detectable found | others found |
|---|---|---|---|---|---|---|---|---|---|
| plain | 0.00 | 6.6 | 17.1 | 6.1 | 0 of 0 | 111 | 0.80 | 0 of 0 | 0 of 0 |
| wide | 1.00 | 6.5 | 6.3 | 2.3 | 0 of 0 | 2 | 0.03 | 0 of 0 | 0 of 0 |
| white | 1.00 | 6.5 | 6.4 | 2.3 | 0 of 0 | 2 | 0.03 | 0 of 0 | 0 of 0 |
| oracle | 1.00 | 6.7 | 6.6 | 2.3 | 0 of 0 | 1 | 0.01 | 0 of 0 | 0 of 0 |

| first ÷ second (above 1: the second is better) | range | median | better / 2x better / 2x worse | course | speed |
|---|---|---|---|---|---|
| told: wide / white | 0.96 [0.875, 1.034] | 1.01 | 0.56 / 0.01 / 0.07 | 0.97 [0.803, 1.166] | 0.94 [0.831, 1.050] |
| system: wide / white | 0.92 [0.798, 1.040] | 1.01 | 0.55 / 0.03 / 0.10 | 0.98 [0.806, 1.196] | 0.95 [0.805, 1.111] |
| told: wide / oracle | 0.99 [0.893, 1.085] | 1.00 | 0.54 / 0.03 / 0.06 | 1.03 [0.839, 1.283] | 0.99 [0.869, 1.130] |
| system: wide / oracle | 0.96 [0.820, 1.119] | 1.03 | 0.56 / 0.04 / 0.10 | 1.14 [0.908, 1.463] | 1.01 [0.836, 1.212] |
| told: plain / wide | 1.02 [1.002, 1.045] | 1.00 | 0.50 / 0.01 / 0.00 | 1.04 [0.994, 1.099] | 1.08 [1.018, 1.170] |
| system: plain / wide | 2.30 [1.797, 2.940] | 1.60 | 0.69 / 0.42 / 0.04 | 2.60 [1.760, 3.905] | 1.99 [1.358, 2.944] |
| told: white / oracle | 1.03 [0.991, 1.088] | 1.00 | 0.50 / 0.01 / 0.00 | 1.06 [0.959, 1.211] | 1.06 [0.985, 1.154] |
| system: white / oracle | 1.05 [0.985, 1.121] | 1.00 | 0.51 / 0.03 / 0.01 | 1.17 [1.027, 1.363] | 1.06 [0.931, 1.188] |

## quiet: 20 periods

| errors treated as | acted on | told: range % | splitter: range % | course ° | found | invented | periods given a turn | detectable found | others found |
|---|---|---|---|---|---|---|---|---|---|
| plain | 0.00 | 1.4 | 1.4 | 0.6 | 0 of 0 | 0 | 0.00 | 0 of 0 | 0 of 0 |
| wide | 0.15 | 1.4 | 1.4 | 0.6 | 0 of 0 | 0 | 0.00 | 0 of 0 | 0 of 0 |
| white | 0.15 | 1.4 | 1.4 | 1.0 | 0 of 0 | 0 | 0.00 | 0 of 0 | 0 of 0 |

| first ÷ second (above 1: the second is better) | range | median | better / 2x better / 2x worse | course | speed |
|---|---|---|---|---|---|
| told: wide / white | 1.18 [0.997, 1.556] | 1.00 | 0.10 / 0.10 / 0.00 | 1.14 [0.933, 1.570] | 1.07 [0.999, 1.210] |
| system: wide / white | 0.99 [0.827, 1.172] | 1.00 | 0.05 / 0.05 / 0.05 | 1.01 [0.916, 1.118] | 1.05 [0.998, 1.176] |
| told: plain / wide | 1.00 [1.000, 1.000] | 1.00 | 0.10 / 0.00 / 0.00 | 1.00 [1.000, 1.000] | 1.04 [1.000, 1.110] |
| system: plain / wide | 1.01 [1.000, 1.016] | 1.00 | 0.05 / 0.00 / 0.00 | 1.00 [1.000, 1.006] | 1.00 [1.000, 1.009] |

## real: 73 periods

| errors treated as | acted on | told: range % | splitter: range % | course ° | found | invented | periods given a turn | detectable found | others found |
|---|---|---|---|---|---|---|---|---|---|
| plain | 0.00 | 5.2 | 2.4 | 1.2 | 30 of 62 | 140 | 0.84 | 29 of 56 | 1 of 6 |
| wide | 0.00 | 5.2 | 2.4 | 1.2 | 30 of 62 | 140 | 0.84 | 29 of 56 | 1 of 6 |
| white | 0.00 | 5.2 | 2.4 | 1.2 | 30 of 62 | 140 | 0.84 | 29 of 56 | 1 of 6 |

| first ÷ second (above 1: the second is better) | range | median | better / 2x better / 2x worse | course | speed |
|---|---|---|---|---|---|
| told: wide / white | 1.00 [1.000, 1.000] | 1.00 | 0.00 / 0.00 / 0.00 | 1.00 [1.000, 1.000] | 1.00 [1.000, 1.000] |
| system: wide / white | 1.00 [1.000, 1.000] | 1.00 | 0.00 / 0.00 / 0.00 | 1.00 [1.000, 1.000] | 1.00 [1.000, 1.000] |
| told: plain / wide | 1.00 [1.000, 1.000] | 1.00 | 0.00 / 0.00 / 0.00 | 1.00 [1.000, 1.000] | 1.00 [1.000, 1.000] |
| system: plain / wide | 1.00 [1.000, 1.000] | 1.00 | 0.00 / 0.00 / 0.00 | 1.00 [1.000, 1.000] | 1.00 [1.000, 1.000] |

