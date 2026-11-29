# Phase 4.2 results — data volume, diversity and world-model class (reduced night diagnosis)

Updated: 2026-11-24 10:16. Status: PAUSED by the user (09:50) before any cell finished — manifests built, chain stopped; see RUN_LOG_42. Plan: PLAN_42.md.

## 0. Scope tonight
Reduced Stage A (volume: X0.03 / X0.1 / X0.3 / X1, one seed) and Stage B (diversity at a fixed 1,500 episodes: C1 / C3 / C5 / C10, one seed) for the DiT class D only; the historical ensemble is the fixed reference. See RUN_LOG_42 registered defaults.

## 1. Manifests (built 2026-11-24 06:37 on the complete Phase 4.1 development pool: admitted Phase 3.8 + 3.11 play and the matched-sibling play; training split only)
Pool: 66,547 training episodes, 10,351 support-face changes, 11,166 sibling groups (≥ 3), 146 tool × target × grasp × fixture configurations in 521 contexts / 2,595 scenes (23 tools, 21 targets).

Nested volume levels (scene hash u < f; strict subsets by construction; results/phase_4_2/manifests/x42.json):

| level | fraction | episodes | support-change episodes | sibling groups ≥ 3 | configurations | contexts | scenes |
|---|---:|---:|---:|---:|---:|---:|---:|
| X0.03 | 0.03 | 1,808 | 328 | 318 | 47 | 76 | 86 |
| X0.1 | 0.1 | 6,220 | 1,084 | 1,059 | 94 | 186 | 261 |
| X0.3 | 0.3 | 18,789 | 3,009 | 3,194 | 140 | 363 | 738 |
| X0.6 | 0.6 | 38,766 | 5,893 | 6,579 | 143 | 466 | 1,520 |
| X1.0 | 1.0 | 66,547 | 10,351 | 11,166 | 146 | 521 | 2,595 |

The plan's X1 quota (1,500 episodes / 300 support-change attempts / 75 matched roots per configuration) is not reached: the pool averages 456 episodes per configuration; X1 here is the whole pool.

Volume-controlled diversity (fixed 1,500 training episodes; greedy covering over configurations with ≥ 1,500 / C episodes; c42.json):

| level | episodes per configuration | episodes | support-change episodes | tools / targets / fixture categories | feasible |
|---|---:|---:|---:|---|---|
| C1 | 1500 | 1,500 | 175 | 1 / 1 / 1 | yes |
| C3 | 500 | 1,500 | 163 | 3 / 3 / 3 | yes |
| C5 | 300 | 1,500 | 270 | 5 / 5 / 5 | yes |
| C10 | 150 | 1,500 | 187 | 10 / 10 / 5 | yes |

Cells: D (the promoted Phase 4.1 configuration, 2,000 steps, seed 0) on X0.03 / X0.1 / X0.3 / X1 and on C1 / C3 / C5 / C10 (scripts/v42/chain42.sh, armed 06:36, starts after the Phase 4.1 chain); evaluation on the Phase 4.1 promotion and test sets (scripts/v42/eval42.sh).

## 2. Results — pending
