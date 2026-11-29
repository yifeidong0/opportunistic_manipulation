| arm (selector) | roots | success | lost | final rot (°) | final pos (cm) | decisions | ticks | selector latency (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| ens5 | 16 | 0 / 16 (0 %) | 2 | 25.4 | 11.8 | 5.6 | 174 | 0.02 |
| dit5 | 16 | 0 / 16 (0 %) | 2 | 36.5 | 10.3 | 5.7 | 194 | 9.44 |

Paired dit5 − ens5 success over 16 common roots: +0 roots (dit wins 0, ens wins 0, ties 16).

Decision states with simulated candidate pools: 172 (from arms ['dit5', 'ens5']); useful candidate (best simulated window cost < current − 5): 112 / 172.

| selector | contract | mean regret (cost units) | median | top-1 (regret < 1) | states |
|---|---|---:|---:|---:|---:|
| dit5 | nominal commands (online) | 12.84 | 2.51 | 0.45 | 149 |
| dit5 | recorded commands (offline, privileged) | 7.79 | 0.00 | 0.67 | 156 |
| dit5 | self-consistent commands (online) | 17.10 | 6.59 | 0.34 | 150 |
| ens5 | nominal commands (online) | 15.82 | 2.98 | 0.38 | 155 |
| ens5 | recorded commands (offline, privileged) | 6.51 | 0.00 | 0.59 | 157 |
| ens5 | self-consistent commands (online) | 17.42 | 5.43 | 0.35 | 152 |
| random | nominal commands (online) | 20.29 | 12.85 | 0.23 | 144 |
| sim | simulator | 0.00 | 0.00 | 1.00 | 172 |

Paired regret dit5 − ens5: mean -1.85 over 141 states (Wilcoxon p = 0.130).

Paired regret dit5_rec − ens5_rec: mean -0.80 over 146 states (Wilcoxon p = 0.099).

Paired regret dit5 − dit5_rec: mean +7.05 over 143 states (Wilcoxon p = 0.000).

Paired regret ens5 − ens5_rec: mean +8.32 over 147 states (Wilcoxon p = 0.000).

Paired regret dit5_sc − ens5_sc: mean -0.01 over 141 states (Wilcoxon p = 0.944).

Paired regret dit5_sc − dit5: mean +4.29 over 146 states (Wilcoxon p = 0.000).

Paired regret ens5_sc − ens5: mean +0.29 over 148 states (Wilcoxon p = 0.096).

Paired regret dit5_sc − dit5_rec: mean +9.26 over 143 states (Wilcoxon p = 0.000).
