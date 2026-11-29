| arm (selector) | roots | success | lost | final rot (°) | final pos (cm) | decisions | ticks | selector latency (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| random | 16 | 0 / 16 (0 %) | 2 | 42.1 | 11.6 | 5.6 | 183 | – |
| ens5 | 16 | 0 / 16 (0 %) | 1 | 28.8 | 10.4 | 5.9 | 193 | 0.02 |
| dit5 | 16 | 4 / 16 (25 %) | 1 | 19.8 | 7.4 | 5.6 | 175 | 9.98 |
| sim | 16 | 7 / 16 (44 %) | 0 | 6.7 | 3.2 | 5.5 | 183 | – |

Paired dit5 − ens5 success over 16 common roots: +4 roots (dit wins 4, ens wins 0, ties 12).

Decision states with simulated candidate pools: 337 (from arms ['dit5', 'ens5', 'random', 'sim']); useful candidate (best simulated window cost < current − 5): 217 / 337.

| selector | contract | mean regret (cost units) | median | top-1 (regret < 1) | states |
|---|---|---:|---:|---:|---:|
| dit5 | nominal commands (online) | 12.14 | 2.80 | 0.44 | 295 |
| dit5 | recorded commands (offline, privileged) | 9.50 | 0.00 | 0.62 | 310 |
| ens5 | nominal commands (online) | 15.35 | 4.61 | 0.38 | 307 |
| ens5 | recorded commands (offline, privileged) | 8.25 | 0.46 | 0.54 | 309 |
| random | nominal commands (online) | 22.58 | 14.50 | 0.19 | 295 |
| sim | simulator | 0.00 | 0.00 | 1.00 | 337 |

Paired regret dit5 − ens5: mean -2.61 over 284 states (Wilcoxon p = 0.006).

Paired regret dit5_rec − ens5_rec: mean +0.49 over 295 states (Wilcoxon p = 0.351).

Paired regret dit5 − dit5_rec: mean +2.31 over 283 states (Wilcoxon p = 0.000).

Paired regret ens5 − ens5_rec: mean +6.09 over 291 states (Wilcoxon p = 0.000).
