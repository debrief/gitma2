# Tables (by `scripts/research/fan_bands.mjs read` on `rows/`)

## Choosing periods (real AIS, ordinals 0 to 59), gains up to 2 and the AIS model

| periods | bands | 90% range band held the truth | 50% band | half-width × ÷ | median range error | 90% course held | 90% speed held |
|---|---|---|---|---|---|---|---|
| real, 60 | legs | 0.43 [0.35, 0.51] | 0.20 | 1.02 | 1.8% | 0.27 | 0.35 |
| real, 60 | search | 0.72 [0.64, 0.79] | 0.35 | 1.04 | 2.0% | 0.56 | 0.63 |
| real, 60 | search, softened by 3 | 0.55 [0.47, 0.64] | 0.27 | 1.02 | 1.9% | 0.41 | 0.41 |
| real, 60 | search, face value | 0.49 [0.40, 0.57] | 0.22 | 1.02 | 2.2% | 0.31 | 0.28 |
| real, 60 | search + drift x0.25 | 0.74 [0.67, 0.82] | 0.38 | 1.04 | 1.9% | 0.63 | 0.68 |
| real, 60 | search + drift x0.5 | 0.77 [0.70, 0.84] | 0.42 | 1.04 | 2.0% | 0.69 | 0.75 |
| real, 60 | search + drift x1 | 0.82 [0.75, 0.88] | 0.47 | 1.06 | 2.0% | 0.76 | 0.81 |
| real, 60 | search + drift x2 | 0.87 [0.81, 0.92] | 0.57 | 1.08 | 2.0% | 0.84 | 0.86 |
| real, 60 | AIS model | 0.90 [0.84, 0.95] | 0.51 | 1.04 | 1.5% | 0.92 | 0.93 |
| realL, 60 | legs | 0.47 [0.39, 0.55] | 0.23 | 1.02 | 2.9% | 0.28 | 0.38 |
| realL, 60 | search | 0.72 [0.65, 0.79] | 0.36 | 1.04 | 2.1% | 0.55 | 0.64 |
| realL, 60 | search, softened by 3 | 0.55 [0.47, 0.64] | 0.27 | 1.03 | 2.0% | 0.38 | 0.46 |
| realL, 60 | search, face value | 0.47 [0.39, 0.55] | 0.19 | 1.02 | 2.0% | 0.28 | 0.30 |
| realL, 60 | search + drift x0.25 | 0.74 [0.68, 0.81] | 0.39 | 1.04 | 2.2% | 0.62 | 0.70 |
| realL, 60 | search + drift x0.5 | 0.77 [0.70, 0.83] | 0.41 | 1.05 | 2.2% | 0.68 | 0.74 |
| realL, 60 | search + drift x1 | 0.81 [0.74, 0.87] | 0.45 | 1.06 | 2.3% | 0.75 | 0.80 |
| realL, 60 | search + drift x2 | 0.86 [0.80, 0.92] | 0.54 | 1.09 | 2.3% | 0.83 | 0.87 |
| realL, 60 | AIS model | 0.74 [0.65, 0.82] | 0.34 | 1.12 | 5.4% | 0.90 | 0.89 |

## Choosing periods, gains 3, 4 and 6

| periods | bands | 90% range band held the truth | 50% band | half-width × ÷ | median range error | 90% course held | 90% speed held |
|---|---|---|---|---|---|---|---|
| real, 60 | legs | 0.43 [0.35, 0.51] | 0.20 | 1.02 | 1.8% | 0.27 | 0.35 |
| real, 60 | search | 0.72 [0.64, 0.79] | 0.35 | 1.04 | 2.0% | 0.56 | 0.63 |
| real, 60 | search, softened by 3 | 0.55 [0.47, 0.64] | 0.27 | 1.02 | 1.9% | 0.41 | 0.41 |
| real, 60 | search, face value | 0.49 [0.40, 0.57] | 0.22 | 1.02 | 2.2% | 0.31 | 0.28 |
| real, 60 | search + drift x3 | 0.91 [0.86, 0.96] | 0.64 | 1.11 | 2.0% | 0.88 | 0.90 |
| real, 60 | search + drift x4 | 0.93 [0.88, 0.97] | 0.69 | 1.14 | 2.0% | 0.90 | 0.91 |
| real, 60 | search + drift x6 | 0.95 [0.91, 0.98] | 0.75 | 1.20 | 2.1% | 0.94 | 0.94 |
| realL, 60 | legs | 0.47 [0.39, 0.55] | 0.23 | 1.02 | 2.9% | 0.28 | 0.38 |
| realL, 60 | search | 0.72 [0.65, 0.79] | 0.36 | 1.04 | 2.1% | 0.55 | 0.64 |
| realL, 60 | search, softened by 3 | 0.55 [0.47, 0.64] | 0.27 | 1.03 | 2.0% | 0.38 | 0.46 |
| realL, 60 | search, face value | 0.47 [0.39, 0.55] | 0.19 | 1.02 | 2.0% | 0.28 | 0.30 |
| realL, 60 | search + drift x3 | 0.90 [0.85, 0.94] | 0.61 | 1.12 | 2.4% | 0.87 | 0.90 |
| realL, 60 | search + drift x4 | 0.92 [0.87, 0.95] | 0.65 | 1.15 | 2.4% | 0.89 | 0.92 |
| realL, 60 | search + drift x6 | 0.94 [0.91, 0.97] | 0.72 | 1.20 | 2.3% | 0.93 | 0.95 |

## Check periods (real AIS, ordinals 60 and above), which did not choose the gain

| periods | bands | 90% range band held the truth | 50% band | half-width × ÷ | median range error | 90% course held | 90% speed held |
|---|---|---|---|---|---|---|---|
| real, 66 | legs | 0.32 [0.26, 0.39] | 0.15 | 1.02 | 4.4% | 0.25 | 0.33 |
| real, 66 | search | 0.60 [0.52, 0.68] | 0.26 | 1.04 | 3.6% | 0.51 | 0.54 |
| real, 66 | search, softened by 3 | 0.47 [0.39, 0.55] | 0.20 | 1.03 | 3.4% | 0.39 | 0.40 |
| real, 66 | search, face value | 0.36 [0.29, 0.43] | 0.16 | 1.02 | 3.5% | 0.30 | 0.26 |
| real, 66 | search + drift x1 | 0.68 [0.61, 0.76] | 0.37 | 1.06 | 3.5% | 0.69 | 0.71 |
| real, 66 | search + drift x2 | 0.76 [0.70, 0.83] | 0.45 | 1.08 | 3.5% | 0.76 | 0.79 |
| real, 66 | search + drift x3 | 0.81 [0.75, 0.87] | 0.50 | 1.12 | 3.4% | 0.80 | 0.83 |
| real, 66 | search + drift x4 | 0.85 [0.80, 0.90] | 0.53 | 1.15 | 3.3% | 0.84 | 0.87 |
| real, 66 | search + drift x6 | 0.90 [0.86, 0.94] | 0.60 | 1.20 | 3.4% | 0.89 | 0.92 |
| real, 66 | AIS model | 0.90 [0.85, 0.94] | 0.51 | 1.06 | 2.5% | 0.93 | 0.91 |
| realL, 66 | legs | 0.36 [0.30, 0.43] | 0.17 | 1.02 | 4.2% | 0.25 | 0.31 |
| realL, 66 | search | 0.67 [0.59, 0.74] | 0.31 | 1.05 | 3.1% | 0.56 | 0.65 |
| realL, 66 | search, softened by 3 | 0.52 [0.44, 0.59] | 0.24 | 1.03 | 3.6% | 0.41 | 0.45 |
| realL, 66 | search, face value | 0.39 [0.32, 0.47] | 0.14 | 1.02 | 4.3% | 0.30 | 0.27 |
| realL, 66 | search + drift x1 | 0.74 [0.66, 0.81] | 0.41 | 1.06 | 3.0% | 0.73 | 0.80 |
| realL, 66 | search + drift x2 | 0.79 [0.72, 0.86] | 0.49 | 1.10 | 2.9% | 0.80 | 0.85 |
| realL, 66 | search + drift x3 | 0.83 [0.76, 0.89] | 0.55 | 1.12 | 2.9% | 0.83 | 0.88 |
| realL, 66 | search + drift x4 | 0.86 [0.80, 0.92] | 0.59 | 1.14 | 2.9% | 0.86 | 0.90 |
| realL, 66 | search + drift x6 | 0.90 [0.85, 0.95] | 0.65 | 1.21 | 3.1% | 0.90 | 0.93 |
| realL, 66 | AIS model | 0.72 [0.64, 0.80] | 0.33 | 1.15 | 6.6% | 0.89 | 0.85 |

## Simulated targets of used seed 413 (man2L turning with bearings lost, quietL steady with bearings lost, man2A all four bearing errors)

| periods | bands | 90% range band held the truth | 50% band | half-width × ÷ | median range error | 90% course held | 90% speed held |
|---|---|---|---|---|---|---|---|
| man2A, 40 | legs | 0.32 [0.22, 0.42] | 0.11 | 1.07 | 16.4% | 0.28 | 0.23 |
| man2A, 40 | search | 0.87 [0.78, 0.95] | 0.50 | 1.33 | 13.7% | 0.79 | 0.81 |
| man2A, 40 | search, softened by 3 | 0.83 [0.73, 0.91] | 0.39 | 1.29 | 14.2% | 0.70 | 0.71 |
| man2A, 40 | search, face value | 0.63 [0.50, 0.75] | 0.31 | 1.21 | 14.5% | 0.50 | 0.47 |
| man2A, 40 | search + drift x1 | 0.89 [0.80, 0.96] | 0.51 | 1.33 | 13.5% | 0.80 | 0.82 |
| man2A, 40 | search + drift x2 | 0.89 [0.81, 0.96] | 0.52 | 1.33 | 13.6% | 0.81 | 0.85 |
| man2A, 40 | search + drift x3 | 0.90 [0.82, 0.97] | 0.56 | 1.36 | 13.3% | 0.82 | 0.87 |
| man2A, 40 | search + drift x4 | 0.92 [0.84, 0.98] | 0.59 | 1.38 | 12.7% | 0.84 | 0.88 |
| man2A, 40 | search + drift x6 | 0.93 [0.84, 0.99] | 0.62 | 1.43 | 11.4% | 0.86 | 0.92 |
| man2A, 40 | AIS model | 0.92 [0.85, 0.97] | 0.50 | 1.30 | 11.3% | 0.91 | 0.91 |
| man2L, 40 | legs | 0.61 [0.49, 0.74] | 0.32 | 1.13 | 5.1% | 0.65 | 0.72 |
| man2L, 40 | search | 0.93 [0.85, 0.99] | 0.52 | 1.20 | 6.7% | 0.85 | 0.92 |
| man2L, 40 | search, softened by 3 | 0.92 [0.85, 0.98] | 0.50 | 1.17 | 5.7% | 0.83 | 0.83 |
| man2L, 40 | search, face value | 0.87 [0.77, 0.95] | 0.45 | 1.13 | 5.6% | 0.79 | 0.66 |
| man2L, 40 | search + drift x1 | 0.94 [0.86, 1.00] | 0.55 | 1.20 | 6.8% | 0.89 | 0.94 |
| man2L, 40 | search + drift x2 | 0.96 [0.89, 1.00] | 0.59 | 1.22 | 7.1% | 0.90 | 0.95 |
| man2L, 40 | search + drift x3 | 0.97 [0.91, 1.00] | 0.63 | 1.23 | 6.9% | 0.90 | 0.95 |
| man2L, 40 | search + drift x4 | 0.97 [0.92, 1.00] | 0.66 | 1.29 | 6.8% | 0.91 | 0.96 |
| man2L, 40 | search + drift x6 | 0.97 [0.92, 1.00] | 0.72 | 1.39 | 6.9% | 0.92 | 0.99 |
| man2L, 40 | AIS model | 0.68 [0.56, 0.80] | 0.29 | 1.25 | 16.9% | 0.89 | 0.74 |
| quietL, 30 | legs | 0.80 [0.65, 0.93] | 0.55 | 1.06 | 1.6% | 0.90 | 0.93 |
| quietL, 30 | search | 0.97 [0.90, 1.00] | 0.68 | 1.14 | 2.0% | 0.97 | 0.95 |
| quietL, 30 | search, softened by 3 | 0.92 [0.82, 1.00] | 0.65 | 1.11 | 2.0% | 0.96 | 0.91 |
| quietL, 30 | search, face value | 0.90 [0.80, 1.00] | 0.57 | 1.07 | 1.9% | 0.89 | 0.91 |
| quietL, 30 | search + drift x1 | 0.99 [0.96, 1.00] | 0.72 | 1.15 | 2.1% | 1.00 | 0.97 |
| quietL, 30 | search + drift x2 | 1.00 [1.00, 1.00] | 0.74 | 1.18 | 2.0% | 1.00 | 0.97 |
| quietL, 30 | search + drift x3 | 1.00 [1.00, 1.00] | 0.75 | 1.20 | 2.2% | 1.00 | 1.00 |
| quietL, 30 | search + drift x4 | 1.00 [1.00, 1.00] | 0.77 | 1.27 | 2.4% | 1.00 | 1.00 |
| quietL, 30 | search + drift x6 | 1.00 [1.00, 1.00] | 0.81 | 1.34 | 2.3% | 1.00 | 1.00 |
| quietL, 30 | AIS model | 0.77 [0.65, 0.88] | 0.42 | 1.17 | 9.4% | 0.94 | 0.90 |
