# 5.28 seeds — track H, set confirm (6,000 steps; s0 from 5.21, s1 / s2 from 5.28; mean ± std over available seeds)

| model | seeds | rot40 all (°) | rot40 support change (°) | rot10 (°) | pos40 (cm) | closest | spread | energy | face recall | ρ / regret (°) [mean rotation] | ρ / regret [per sample] |
|---|---:|---|---|---|---|---|---|---|---|---|---|
| dit | 3 | 54.9 ± 1.8 | 72.6 ± 2.0 | 42.4 ± 1.0 | 6.0 ± 0.3 | 45.1 ± 0.8 | 11.1 ± 1.6 | 1.37 ± 0.05 | 0.59 ± 0.04 | 0.16 ± 0.06 / 29.1 ± 2.7 | 0.16 ± 0.06 / 28.9 ± 3.9 |
| ens | 3 | 52.2 ± 1.6 | 73.0 ± 2.1 | 40.7 ± 0.3 | 5.5 ± 0.1 | 39.3 ± 1.5 | 25.5 ± 0.9 | 1.08 ± 0.01 | 0.65 ± 0.04 | 0.22 ± 0.04 / 22.1 ± 1.6 | 0.27 ± 0.02 / 23.3 ± 1.1 |
| historical ensemble (reference) | – | 46.5 | 68.0 | 36.0 | 5.5 | 40.5 | 7.6 | 1.24 | 0.39 | 0.27 / 22.0 | 0.32 / 18.1 |
| no motion (reference) | – | 55.0 | 84.3 | 39.8 | 7.1 | 55.0 | 0.0 | 1.67 | 0.00 | 0.00 / 30.7 | -0.03 / 29.6 |

Paired seed-wise DiT − ensemble (negative = DiT better): rot40: mean +2.73, range [+2.47, +3.14] over 3 seeds; rot40_face: mean -0.44, range [-3.90, +3.09] over 3 seeds; regret: mean +6.93, range [+4.91, +8.39] over 3 seeds; regret_exp: mean +5.63, range [+0.29, +11.27] over 3 seeds; energy: mean +0.29, range [+0.25, +0.36] over 3 seeds
