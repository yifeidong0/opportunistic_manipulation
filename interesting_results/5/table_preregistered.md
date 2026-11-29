| arm (selector) | roots | success | lost | final rot (°) | final pos (cm) | decisions | ticks | selector latency (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| random | 32 | 0 / 32 (0 %) | 5 | 68.5 | 18.1 | 5.7 | 188 | – |
| ens5 | 32 | 0 / 32 (0 %) | 0 | 29.2 | 14.7 | 6.0 | 212 | 0.02 |
| dit5 | 32 | 0 / 32 (0 %) | 3 | 34.7 | 11.0 | 5.8 | 183 | 11.02 |
| sim | 32 | 7 / 32 (22 %) | 1 | 8.1 | 6.7 | 6.0 | 215 | – |

Paired dit5 − ens5 success over 32 common roots: +0 roots (dit wins 0, ens wins 0, ties 32).

Decision states with simulated candidate pools: 735 (from arms ['dit5', 'ens5', 'random', 'sim']); useful candidate (best simulated window cost < current − 5): 493 / 735.

| selector | contract | mean regret (cost units) | median | top-1 (regret < 1) | states |
|---|---|---:|---:|---:|---:|
| dit5 | nominal commands (online) | 15.42 | 6.01 | 0.38 | 635 |
| dit5 | recorded commands (offline, privileged) | 9.09 | 0.35 | 0.53 | 654 |
| ens5 | nominal commands (online) | 15.52 | 4.78 | 0.39 | 660 |
| ens5 | recorded commands (offline, privileged) | 10.98 | 1.30 | 0.49 | 635 |
| random | nominal commands (online) | 27.71 | 15.83 | 0.19 | 648 |
| sim | simulator | 0.00 | 0.00 | 1.00 | 735 |

Paired regret dit5 − ens5: mean +0.58 over 607 states (Wilcoxon p = 0.659).

Paired regret dit5_rec − ens5_rec: mean -2.15 over 605 states (Wilcoxon p = 0.012).

Paired regret dit5 − dit5_rec: mean +5.66 over 599 states (Wilcoxon p = 0.000).

Paired regret ens5 − ens5_rec: mean +3.17 over 594 states (Wilcoxon p = 0.000).
