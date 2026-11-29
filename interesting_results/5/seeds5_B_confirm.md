# 5.28 seeds — track B, set confirm (6,000 steps; s0 from 5.21, s1 / s2 from 5.28; mean ± std over available seeds)

| model | seeds | rot40 all (°) | rot40 support change (°) | rot10 (°) | pos40 (cm) | closest | spread | energy | face recall | ρ / regret (°) [mean rotation] | ρ / regret [per sample] |
|---|---:|---|---|---|---|---|---|---|---|---|---|
| dit | 3 | 7.2 ± 0.3 | – | 5.4 ± 0.1 | 1.7 ± 0.1 | 4.8 ± 0.3 | 2.1 ± 0.3 | 0.25 ± 0.01 | – | 0.28 ± 0.12 / 5.6 ± 0.2 | 0.28 ± 0.12 / 5.6 ± 0.1 |
| ens | 3 | 9.3 ± 0.4 | – | 7.6 ± 0.2 | 2.3 ± 0.0 | 5.8 ± 0.1 | 5.5 ± 0.3 | 0.28 ± 0.01 | – | 0.21 ± 0.05 / 6.7 ± 0.6 | 0.24 ± 0.02 / 6.7 ± 0.8 |
| historical ensemble (reference) | – | 8.0 | – | 6.5 | 1.9 | 6.4 | 1.8 | 0.28 | – | 0.57 / 3.9 | 0.56 / 3.9 |
| no motion (reference) | – | 13.1 | – | 9.4 | 5.1 | 13.1 | 0.0 | 0.74 | – | 0.00 / 8.4 | 0.03 / 8.2 |

Paired seed-wise DiT − ensemble (negative = DiT better): rot40: mean -2.07, range [-2.88, -1.33] over 3 seeds; regret: mean -1.05, range [-1.83, -0.48] over 3 seeds; regret_exp: mean -1.06, range [-2.14, -0.44] over 3 seeds; energy: mean -0.03, range [-0.04, -0.02] over 3 seeds
