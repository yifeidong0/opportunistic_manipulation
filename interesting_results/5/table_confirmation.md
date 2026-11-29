| arm (selector) | roots | success | lost | final rot (°) | final pos (cm) | decisions | ticks | selector latency (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| random | 32 | 0 / 32 (0 %) | 1 | 42.2 | 14.5 | 6.0 | 192 | – |
| ens5 | 32 | 1 / 32 (3 %) | 2 | 37.0 | 9.7 | 5.8 | 195 | 0.02 |
| dit5 | 32 | 4 / 32 (12 %) | 4 | 33.4 | 8.7 | 5.8 | 192 | 10.21 |
| sim | 32 | 11 / 32 (34 %) | 1 | 5.6 | 4.9 | 5.7 | 214 | – |

Paired dit5 − ens5 success over 32 common roots: +3 roots (dit wins 3, ens wins 0, ties 29).

Decision states with simulated candidate pools: 713 (from arms ['dit5', 'ens5', 'random', 'sim']); useful candidate (best simulated window cost < current − 5): 447 / 713.

| selector | contract | mean regret (cost units) | median | top-1 (regret < 1) | states |
|---|---|---:|---:|---:|---:|
| dit5 | nominal commands (online) | 14.98 | 2.09 | 0.44 | 645 |
| dit5 | recorded commands (offline, privileged) | 9.84 | 0.00 | 0.56 | 653 |
| ens5 | nominal commands (online) | 17.78 | 4.29 | 0.37 | 651 |
| ens5 | recorded commands (offline, privileged) | 9.44 | 0.40 | 0.53 | 668 |
| random | nominal commands (online) | 23.44 | 14.85 | 0.19 | 656 |
| sim | simulator | 0.00 | 0.00 | 1.00 | 713 |

Paired regret dit5 − ens5: mean -3.14 over 614 states (Wilcoxon p = 0.003).

Paired regret dit5_rec − ens5_rec: mean +0.34 over 637 states (Wilcoxon p = 0.735).

Paired regret dit5 − dit5_rec: mean +4.92 over 623 states (Wilcoxon p = 0.000).

Paired regret ens5 − ens5_rec: mean +8.68 over 627 states (Wilcoxon p = 0.000).
