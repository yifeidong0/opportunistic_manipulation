# Phase 3.3 results — free exploration toward 80 % with physically grasped tools

Updated 2026-11-09 09:17 CET. **Status: FINAL (round 1 + round 2).** Built by `scripts/v33/page33.py` from the records on disk (commit 0272154). Plan: `PLAN_33.md`; log: `RUN_LOG_33.md`; report: `REPORT_33.md`.

## 0. Round 2: environments with 0 or 1 fixture, no thin-box-upright goals (BENCH01, 710 trials) — a1c vs a1 vs the Phase 3.2 method

BENCH01 = the Phase 3.2 benchmark trials with at most one fixture (438 two-fixture trials removed) and without goals that stand a thin lying box upright (28 removed; geometric rule, scripts/v33/bench01_33.py). Same scenes and procedure, so every comparison is paired. a1c: round-2 method: a1 (arc fix) with the world model W33c retrained from scratch on the cleaned play data (<= 1 fixture scenes, cut at drops, implausible episodes removed); nothing else changed

Records: a1c 710/710, a1 710/710, Phase 3.2 710/710.

| split | Phase 3.2 method | a1 (round 1) | a1c (round 2) | a1c − 3.2: pairs, Δ pp [95 %], discordant, p | a1c − a1: pairs, Δ pp [95 %], discordant, p |
|---|---|---|---|---|---|
| seen grasps (ID) | 131/264 = 49.6 % [43.6, 55.6] | 139/261 = 53.3 % [47.2, 59.2] | 127/254 = 50.0 % [43.9, 56.1] | 240, -1.2 [-6.7, +4.2], 21/24, 0.766 | 238, -2.9 [-8.0, +1.7], 15/22, 0.324 |
| held-out grasp families (OOD) | 117/231 = 50.6 % [44.2, 57.0] | 128/233 = 54.9 % [48.5, 61.2] | 135/239 = 56.5 % [50.1, 62.6] | 214, +4.2 [-1.9, +9.8], 26/17, 0.222 | 216, +1.9 [-3.7, +6.9], 20/16, 0.618 |
| all | 248/495 = 50.1 % [45.7, 54.5] | 267/494 = 54.0 % [49.6, 58.4] | 262/493 = 53.1 % [48.7, 57.5] | 454, +1.3 [-2.9, +5.3], 47/41, 0.594 | 454, -0.7 [-4.2, +3.1], 35/38, 0.815 |

| goal stratum | Phase 3.2 | a1 | a1c | a1c − a1 (pairs, Δ pp, discordant) |
|---|---|---|---|---|
| reorientation · face | 11/95 = 11.6 % [6.6, 19.6] | 22/94 = 23.4 % [16.0, 32.9] | 17/93 = 18.3 % [11.7, 27.3] | 86, -2.3, 6/8 |
| reorientation · yaw | 68/98 = 69.4 % [59.7, 77.6] | 75/98 = 76.5 % [67.2, 83.8] | 77/101 = 76.2 % [67.1, 83.5] | 90, +2.2, 8/6 |
| repose · face | 7/74 = 9.5 % [4.7, 18.3] | 2/72 = 2.8 % [0.8, 9.6] | 5/72 = 6.9 % [3.0, 15.2] | 69, +2.9, 3/1 |
| repose · yaw | 32/79 = 40.5 % [30.4, 51.5] | 38/81 = 46.9 % [36.4, 57.7] | 34/78 = 43.6 % [33.1, 54.6] | 73, -1.4, 11/12 |
| reposition | 130/149 = 87.2 % [80.9, 91.7] | 130/149 = 87.2 % [80.9, 91.7] | 129/149 = 86.6 % [80.2, 91.1] | 136, -2.9, 7/11 |

Failures on the 438 trials valid for all three:

| failure | Phase 3.2 | a1 | a1c |
|---|---|---|---|
| drop | 57 | 52 | 50 |
| timeout | 119 | 102 | 109 |
| cube_lost | 27 | 37 | 34 |
| tcp_out_of_workspace | 11 | 14 | 17 |
| unsafe_force | 1 | 0 | 0 |

## 1. Benchmark: Phase 3.3 method (a1) vs Phase 3.2 method (w32) on the Phase 3.2 benchmark, physical grasp

Phase 3.3 method: BUG FIX (flag arc_tip): rotation-following contacts rotate the tool's contact point about the pivot instead of the TCP (old: tool contact point off the material arc by a median 15 cm, max 22 cm, 18 proposals checked offline 23:55)

Records: 1176/1176 benchmark trials (1,176 requested). Same trial list, same acquisition / transport / settle procedure, same success rule (30° / 3 cm, 3 settled ticks, tool retained). The benchmark was evaluated before (Phase 3.2): *previously evaluated*, not pristine; no tuning on it in Phase 3.3 (development on DEVSET_33).

| split | Phase 3.2 method SR over valid [95 % Wilson] | Phase 3.3 method SR over valid | paired: trials valid for both | 3.3 / 3.2 SR (%) | Δ pp [paired bootstrap 95 %] | discordant (3.3 only / 3.2 only) | McNemar p |
|---|---|---|---|---|---|---|---|
| seen grasps (ID) | 209/423 = 49.4 % [44.7, 54.2] | 218/418 = 52.2 % [47.4, 56.9] | 404 | 51.7 / 49.3 | +2.5 [-1.0, +6.2] | 32 / 22 | 0.220 |
| held-out grasp families (OOD) | 180/372 = 48.4 % [43.4, 53.5] | 194/374 = 51.9 % [46.8, 56.9] | 358 | 51.4 / 48.3 | +3.1 [-0.8, +7.3] | 33 / 22 | 0.177 |
| all | 389/795 = 48.9 % [45.5, 52.4] | 412/792 = 52.0 % [48.5, 55.5] | 762 | 51.6 / 48.8 | +2.8 [+0.0, +5.5] | 65 / 44 | 0.055 |

SR columns are over each run's own valid trials (validity = the pre-registered invalid-start rule, evaluated per run); the paired columns use trials valid in both runs.

### By goal stratum

| group | 3.2 SR | 3.3 SR | paired n | 3.3 / 3.2 (%) | Δ pp [95 %] | discordant | McNemar p | 3.3 drops / 3.2 drops |
|---|---|---|---|---|---|---|---|---|
| reorientation · face | 19/148 = 12.8 % [8.4, 19.2] | 34/155 = 21.9 % [16.1, 29.1] | 148 | 20.9 / 12.8 | +8.1 [+2.0, +14.9] | 19 / 7 | 0.029 | 30 / 31 |
| reorientation · yaw | 100/141 = 70.9 % [63.0, 77.8] | 122/156 = 78.2 % [71.1, 84.0] | 141 | 78.0 / 70.9 | +7.1 [-1.4, +16.3] | 25 / 15 | 0.154 | 11 / 21 |
| repose · face | 8/131 = 6.1 % [3.1, 11.6] | 4/132 = 3.0 % [1.2, 7.5] | 131 | 3.1 / 6.1 | -3.1 [-7.6, +1.5] | 3 / 7 | 0.344 | 28 / 26 |
| repose · yaw | 47/113 = 41.6 % [32.9, 50.8] | 54/120 = 45.0 % [36.4, 53.9] | 113 | 44.2 / 41.6 | +2.7 [-7.1, +12.4] | 18 / 15 | 0.728 | 11 / 13 |
| reposition | 198/229 = 86.5 % [81.4, 90.3] | 198/229 = 86.5 % [81.4, 90.3] | 229 | 86.5 / 86.5 | +0.0 [+0.0, +0.0] | 0 / 0 | 1.000 | 21 / 21 |

### By tool

| group | 3.2 SR | 3.3 SR | paired n | 3.3 / 3.2 (%) | Δ pp [95 %] | discordant | McNemar p | 3.3 drops / 3.2 drops |
|---|---|---|---|---|---|---|---|---|
| 006_mustard_bottle | 18/41 = 43.9 % [29.9, 59.0] | 23/50 = 46.0 % [33.0, 59.6] | 41 | 43.9 / 43.9 | +0.0 [-9.8, +9.8] | 2 / 2 | 1.000 | 15 / 14 |
| 022_windex_bottle | 8/23 = 34.8 % [18.8, 55.1] | 10/24 = 41.7 % [24.5, 61.2] | 23 | 39.1 / 34.8 | +4.3 [-13.0, +21.7] | 3 / 2 | 1.000 | 2 / 1 |
| 025_mug | 16/43 = 37.2 % [24.4, 52.1] | 18/44 = 40.9 % [27.7, 55.6] | 43 | 39.5 / 37.2 | +2.3 [-11.6, +16.3] | 5 / 4 | 1.000 | 11 / 15 |
| 030_fork | 24/53 = 45.3 % [32.7, 58.5] | 27/54 = 50.0 % [37.1, 62.9] | 53 | 50.9 / 45.3 | +5.7 [+0.0, +13.2] | 3 / 0 | 0.250 | 10 / 5 |
| 031_spoon | 27/51 = 52.9 % [39.5, 65.9] | 31/51 = 60.8 % [47.1, 73.0] | 51 | 60.8 / 52.9 | +7.8 [-2.0, +19.6] | 6 / 2 | 0.289 | 1 / 6 |
| 032_knife | 25/50 = 50.0 % [36.6, 63.4] | 29/52 = 55.8 % [42.3, 68.4] | 50 | 56.0 / 50.0 | +6.0 [-6.0, +18.0] | 6 / 3 | 0.508 | 2 / 7 |
| 033_spatula | 22/49 = 44.9 % [31.9, 58.7] | 24/50 = 48.0 % [34.8, 61.5] | 49 | 46.9 / 44.9 | +2.0 [-8.2, +12.2] | 4 / 3 | 1.000 | 0 / 3 |
| 035_power_drill | 11/24 = 45.8 % [27.9, 64.9] | 11/28 = 39.3 % [23.6, 57.6] | 24 | 37.5 / 45.8 | -8.3 [-20.8, +0.0] | 0 / 2 | 0.500 | 9 / 9 |
| 037_scissors | 29/46 = 63.0 % [48.6, 75.5] | 31/47 = 66.0 % [51.7, 77.8] | 46 | 65.2 / 63.0 | +2.2 [-8.7, +13.0] | 4 / 3 | 1.000 | 1 / 1 |
| 038_padlock | 28/51 = 54.9 % [41.4, 67.7] | 24/53 = 45.3 % [32.7, 58.5] | 51 | 45.1 / 54.9 | -9.8 [-21.6, +2.0] | 2 / 7 | 0.180 | 5 / 4 |
| 040_large_marker | 14/34 = 41.2 % [26.4, 57.8] | 15/35 = 42.9 % [28.0, 59.1] | 34 | 41.2 / 41.2 | +0.0 [-8.8, +8.8] | 1 / 1 | 1.000 | 9 / 12 |
| 042_adjustable_wrench | 21/51 = 41.2 % [28.8, 54.8] | 23/51 = 45.1 % [32.3, 58.6] | 51 | 45.1 / 41.2 | +3.9 [-5.9, +13.8] | 5 / 3 | 0.727 | 14 / 12 |
| 043_phillips_screwdriver | 30/58 = 51.7 % [39.2, 64.1] | 40/59 = 67.8 % [55.1, 78.3] | 58 | 67.2 / 51.7 | +15.5 [+6.9, +25.9] | 9 / 0 | 0.004 | 5 / 9 |
| 044_flat_screwdriver | 26/51 = 51.0 % [37.7, 64.1] | 29/51 = 56.9 % [43.3, 69.5] | 51 | 56.9 / 51.0 | +5.9 [-3.9, +15.7] | 5 / 2 | 0.453 | 4 / 2 |
| 048_hammer | 26/47 = 55.3 % [41.2, 68.6] | 32/49 = 65.3 % [51.3, 77.1] | 47 | 66.0 / 55.3 | +10.6 [-2.1, +23.4] | 7 / 2 | 0.180 | 2 / 2 |
| 065-a_cups | 20/45 = 44.4 % [30.9, 58.8] | 21/49 = 42.9 % [30.0, 56.7] | 45 | 40.0 / 44.4 | -4.4 [-15.6, +6.7] | 2 / 4 | 0.688 | 8 / 8 |
| 072-c_toy_airplane | 27/45 = 60.0 % [45.5, 73.0] | 24/45 = 53.3 % [39.1, 67.1] | 45 | 53.3 / 60.0 | -6.7 [-17.8, +2.2] | 1 / 4 | 0.375 | 3 / 2 |

### By grasp family

| group | 3.2 SR | 3.3 SR | paired n | 3.3 / 3.2 (%) | Δ pp [95 %] | discordant | McNemar p | 3.3 drops / 3.2 drops |
|---|---|---|---|---|---|---|---|---|
| A-handle | 68/127 = 53.5 % [44.9, 62.0] | 75/134 = 56.0 % [47.5, 64.1] | 127 | 55.9 / 53.5 | +2.4 [-4.7, +9.4] | 12 / 9 | 0.664 | 21 / 18 |
| A-head | 50/89 = 56.2 % [45.8, 66.0] | 61/93 = 65.6 % [55.5, 74.5] | 89 | 64.0 / 56.2 | +7.9 [-1.1, +16.9] | 12 / 5 | 0.143 | 7 / 12 |
| T-handle | 107/256 = 41.8 % [35.9, 47.9] | 118/267 = 44.2 % [38.4, 50.2] | 256 | 44.1 / 41.8 | +2.3 [-1.6, +6.2] | 16 / 10 | 0.327 | 41 / 45 |
| T-head | 58/120 = 48.3 % [39.6, 57.2] | 64/123 = 52.0 % [43.3, 60.7] | 120 | 51.7 / 48.3 | +3.3 [-3.3, +10.0] | 11 / 7 | 0.481 | 21 / 21 |
| T-mid | 89/170 = 52.4 % [44.9, 59.7] | 94/175 = 53.7 % [46.3, 60.9] | 170 | 52.9 / 52.4 | +0.6 [-5.3, +6.5] | 14 / 13 | 1.000 | 11 / 16 |

### By constraint type

| group | 3.2 SR | 3.3 SR | paired n | 3.3 / 3.2 (%) | Δ pp [95 %] | discordant | McNemar p | 3.3 drops / 3.2 drops |
|---|---|---|---|---|---|---|---|---|
| block | 46/104 = 44.2 % [35.1, 53.8] | 54/107 = 50.5 % [41.1, 59.8] | 104 | 51.0 / 44.2 | +6.7 [+0.0, +13.5] | 10 / 3 | 0.092 | 12 / 15 |
| channel | 39/83 = 47.0 % [36.6, 57.6] | 46/86 = 53.5 % [43.0, 63.7] | 83 | 53.0 / 47.0 | +6.0 [-1.2, +14.5] | 8 / 3 | 0.227 | 12 / 12 |
| corner | 39/90 = 43.3 % [33.6, 53.6] | 39/91 = 42.9 % [33.2, 53.1] | 90 | 42.2 / 43.3 | -1.1 [-8.9, +6.7] | 6 / 7 | 1.000 | 17 / 25 |
| gap | 55/94 = 58.5 % [48.4, 67.9] | 59/99 = 59.6 % [49.7, 68.7] | 94 | 60.6 / 58.5 | +2.1 [-4.3, +8.5] | 6 / 4 | 0.754 | 12 / 8 |
| none | 38/91 = 41.8 % [32.2, 52.0] | 45/98 = 45.9 % [36.4, 55.8] | 91 | 45.1 / 41.8 | +3.3 [-5.5, +12.1] | 10 / 7 | 0.629 | 12 / 10 |
| rail | 49/96 = 51.0 % [41.2, 60.8] | 54/98 = 55.1 % [45.2, 64.6] | 96 | 54.2 / 51.0 | +3.1 [-6.2, +11.5] | 11 / 8 | 0.648 | 11 / 14 |
| step | 55/101 = 54.5 % [44.8, 63.8] | 58/103 = 56.3 % [46.7, 65.5] | 101 | 55.4 / 54.5 | +1.0 [-5.9, +7.9] | 8 / 7 | 1.000 | 9 / 11 |
| wall | 51/103 = 49.5 % [40.1, 59.0] | 57/110 = 51.8 % [42.6, 60.9] | 103 | 50.5 / 49.5 | +1.0 [-4.9, +6.8] | 6 / 5 | 1.000 | 16 / 17 |

### Failure taxonomy (trials valid for both)

| failure | Phase 3.2 method | Phase 3.3 method |
|---|---|---|
| drop | 112 | 100 |
| timeout | 214 | 188 |
| cube_lost | 47 | 57 |
| tcp_out_of_workspace | 15 | 24 |
| unsafe_force | 2 | 0 |
| other | 0 | 0 |

### Mechanism: executed primitives on the same trials (decision log)

Contact = ticks with a tool–object contact force > 0.3 N during the primitive; tilt = largest change of the object's gravity direction (body frame) during it.

| goal | primitive | method | executions | median contact ticks | no contact at all | tilt > 20° |
|---|---|---|---|---|---|---|
| face | arc | Phase 3.2 | 1927 | 2 | 24 % | 11 % |
| face | arc | Phase 3.3 | 2041 | 3 | 21 % | 15 % |
| face | push | Phase 3.2 | 451 | 8 | 14 % | 13 % |
| face | push | Phase 3.3 | 434 | 8 | 13 % | 14 % |
| face | rise | Phase 3.2 | 391 | 6 | 14 % | 20 % |
| face | rise | Phase 3.3 | 366 | 6 | 17 % | 22 % |
| face | mem | Phase 3.2 | 329 | 7 | 7 % | 26 % |
| face | mem | Phase 3.3 | 440 | 6 | 7 % | 27 % |
| face | retry | Phase 3.2 | 345 | 8 | 5 % | 26 % |
| face | retry | Phase 3.3 | 343 | 10 | 4 % | 34 % |
| face | geo | Phase 3.2 | 428 | 3 | 27 % | 5 % |
| face | geo | Phase 3.3 | 410 | 2 | 34 % | 3 % |
| yaw | arc | Phase 3.2 | 1177 | 3 | 22 % | 8 % |
| yaw | arc | Phase 3.3 | 1202 | 3 | 23 % | 8 % |
| yaw | push | Phase 3.2 | 315 | 5 | 20 % | 19 % |
| yaw | push | Phase 3.3 | 321 | 5 | 20 % | 21 % |
| yaw | rise | Phase 3.2 | 41 | 8 | 17 % | 32 % |
| yaw | rise | Phase 3.3 | 44 | 5 | 16 % | 30 % |
| yaw | mem | Phase 3.2 | 520 | 5 | 9 % | 9 % |
| yaw | mem | Phase 3.3 | 604 | 5 | 8 % | 7 % |
| yaw | retry | Phase 3.2 | 141 | 8 | 11 % | 25 % |
| yaw | retry | Phase 3.3 | 139 | 10 | 8 % | 21 % |
| yaw | geo | Phase 3.2 | 156 | 2 | 35 % | 6 % |
| yaw | geo | Phase 3.3 | 112 | 2 | 41 % | 5 % |

### Face-change goals by object shape (thinnest / longest hull extent)

| shape | objects | Phase 3.2 SR | Phase 3.3 SR | paired n |
|---|---|---|---|---|
| flat (< 0.35) | 003_cracker_bo, 071_nine_hole_, Schleich_Afric, Thomas_Friends | 9/81 | 5/81 | 81 |
| intermediate (0.35-0.6) | 008_pudding_bo, 036_wood_block, 073-a_lego_dup, BlackBlack_Nin, Great_Dinos_Tr, Lego_Friends_M | 10/117 | 19/117 | 117 |
| compact (>= 0.6) | 061_foam_brick, 3D_Dollhouse_S, COAST_GUARD_BO, Circo_Fish_Too, Ecoforms_Plant | 8/81 | 11/81 | 81 |

## 2. Development screening (DEVSET_33: 198 trials, scenes disjoint from the benchmark, seen non-matrix grasps), all against b32 = the Phase 3.2 method

Exploratory: many variants were stopped early (records kept, not used for claims); only variants with ≥ 60 paired trials support a statement. Paired = trials valid for both.

| controller | what it changes | records | SR over valid | paired n | ctrl / b32 (%) | Δ pp [95 %] | discordant | McNemar p | face-goal trials: ctrl / b32 |
|---|---|---|---|---|---|---|---|---|---|
| b32 | baseline: Phase 3.2 method (W32 + MPC, retention-risk term), unchanged | 198 | 68/132 = 51.5 % [43.1, 59.9] | — | — | — | — | — | — |
| c1 | commit-through execution: a contact leg that ends while the measured goal error is falling and the object still moves is extended from the measured po | 25 | 9/18 = 50.0 % [29.0, 71.0] | 18 | 50.0 / 55.6 | -5.6 [-16.7, +0.0] | 0 / 1 | 1.000 | 1 / 2 of 7 |
| f1 | fixture affordance proposals (Phase 2.9 drive / brace / slide / pivot samples from the scene boxes) take 25 % of the candidates | 25 | 10/17 = 58.8 % [36.0, 78.4] | 15 | 60.0 / 66.7 | -6.7 [-20.0, +0.0] | 0 / 1 | 1.000 | 1 / 2 of 5 |
| s1 | measured slip guard: in-hand slip > 3 mm or 4 deg within 5 ticks while touching -> back off 3 ticks and re-plan | 21 | 8/15 = 53.3 % [30.1, 75.2] | 15 | 53.3 / 60.0 | -6.7 [-20.0, +0.0] | 0 / 1 | 1.000 | 1 / 1 of 5 |
| w1 | release-aware scoring: W32 rollout continues 20 ticks after the primitive with the tool backing off; cost = goal error at the end of that rollout | 21 | 11/17 = 64.7 % [41.3, 82.7] | 15 | 66.7 / 60.0 | +6.7 [-13.3, +26.8] | 2 / 1 | 1.000 | 1 / 1 of 5 |
| o1 | optimistic ensemble aggregation for goals that need a support-face change (mean of the best 40 % of members instead of the worst 40 %): a tip is a rar | 21 | 8/15 = 53.3 % [30.1, 75.2] | 14 | 57.1 / 57.1 | +0.0 [+0.0, +0.0] | 0 / 0 | 1.000 | 0 / 0 of 4 |
| d1 | depth-2 world-model lookahead (6 best first moves x 8 follow-ups incl. fixture affordances) + fixture affordance proposals (25 %) | 21 | 10/16 = 62.5 % [38.6, 81.5] | 14 | 64.3 / 64.3 | +0.0 [-21.4, +21.4] | 1 / 1 | 1.000 | 1 / 1 of 4 |
| t1 | Thompson ranking when stuck: no 5 deg progress in 80 ticks -> rank by one random ensemble member | 22 | 9/16 = 56.2 % [33.2, 76.9] | 16 | 56.2 / 62.5 | -6.2 [-18.8, +0.0] | 0 / 1 | 1.000 | 1 / 2 of 6 |
| k1 | larger proposal search: 48 candidates scored (24), 400 extra proposals for the inverse-kinematics filter (232) | 21 | 7/13 = 53.8 % [29.1, 76.8] | 13 | 53.8 / 61.5 | -7.7 [-30.8, +15.4] | 1 / 2 | 1.000 | 0 / 1 of 4 |
| g1 | stable-face subgoal for two-tip flips: when the goal down direction is > 120 deg from the current one, first tilt onto an intermediate stable hull fac | 6 | 4/4 = 100.0 % [51.0, 100.0] | 4 | 100.0 / 100.0 | +0.0 [+0.0, +0.0] | 0 / 0 | 1.000 | 1 / 1 of 1 |
| v1 | closed-loop rotation-following contact (MPC28 servo, off in 3.2): the remaining arc waypoints are recomputed from the measured object pose every 2 tic | 9 | 5/6 = 83.3 % [43.6, 97.0] | 6 | 83.3 / 100.0 | -16.7 [-50.0, +0.0] | 0 / 1 | 1.000 | 0 / 1 of 1 |
| p1 | deeper contact: commanded contact depth along the approach x2 (generator delta_scale 2) | 9 | 6/6 = 100.0 % [61.0, 100.0] | 6 | 100.0 / 100.0 | +0.0 [+0.0, +0.0] | 0 / 0 | 1.000 | 1 / 1 of 1 |
| e1 | follow-through (MPC28 extend, off in 3.2): a contact leg that ends with the tool touching and the goal error still falling is extended (<= 3 times) | 9 | 6/6 = 100.0 % [61.0, 100.0] | 6 | 100.0 / 100.0 | +0.0 [+0.0, +0.0] | 0 / 0 | 1.000 | 1 / 1 of 1 |
| r1 | longer measured-response retries: a contact that tilted the object and lost it is repeated at 1.6 / 2.4 / 3.2 x its length (arc angle <= 150 deg), up  | 15 | 9/11 = 81.8 % [52.3, 94.9] | 11 | 81.8 / 81.8 | +0.0 [+0.0, +0.0] | 0 / 0 | 1.000 | 1 / 1 of 3 |
| m1 | slower sustained pushes: speed caps of contact legs drawn from 0.25 / 0.4 / 0.6 (3.2: 0.4 / 0.6 / 0.9) for sampled and rotation-following contacts | 15 | 7/10 = 70.0 % [39.7, 89.2] | 10 | 70.0 / 80.0 | -10.0 [-30.0, +0.0] | 0 / 1 | 1.000 | 1 / 1 of 3 |
| C1 | combination C1 (face goals + persistence): stable-face subgoal for two-tip flips (g1) + risk-seeking ranking on face-change goals (o2) + longer measur | 33 | 11/21 = 52.4 % [32.4, 71.7] | 20 | 55.0 / 60.0 | -5.0 [-15.0, +0.0] | 0 / 1 | 1.000 | 0 / 0 of 6 |
| C2 | combination C2 = C1 + fixture affordance proposals (f1) + closed-loop rotation-following servo (v1) | 33 | 14/21 = 66.7 % [45.4, 82.8] | 18 | 66.7 / 61.1 | +5.6 [-11.1, +22.2] | 2 / 1 | 1.000 | 0 / 0 of 5 |
| n1 | risk-neutral ranking: expected (member-mean) stage cost, no disagreement penalty (3.2: mean of the worst 40 % of members + 0.15 x disagreement); trace | 42 | 16/31 = 51.6 % [34.8, 68.0] | 28 | 50.0 / 53.6 | -3.6 [-10.7, +0.0] | 0 / 1 | 1.000 | 2 / 3 of 12 |
| n2 | n1 + release-aware terminal cost (rollout continues 15 ticks after the primitive with the tool backing off; cost = error at the end) | 39 | 14/28 = 50.0 % [32.6, 67.4] | 25 | 48.0 / 48.0 | +0.0 [-12.0, +12.0] | 1 / 1 | 1.000 | 0 / 1 of 10 |
| a1 | BUG FIX (flag arc_tip): rotation-following contacts rotate the tool's contact point about the pivot instead of the TCP (old: tool contact point off th | 198 | 67/132 = 50.8 % [42.3, 59.1] | 126 | 50.8 / 51.6 | -0.8 [-5.6, +4.0] | 5 / 6 | 1.000 | 7 / 10 of 50 |
| a2 | a1 + closed-loop arc servo after first touch (v1) + follow-through with the tip-correct arc (e1) | 95 | 29/59 = 49.2 % [36.8, 61.6] | 56 | 46.4 / 48.2 | -1.8 [-12.5, +8.9] | 4 / 5 | 1.000 | 2 / 3 of 23 |
| F1 | fixture-exploiting combination: a2 (arc fix + servo + follow-through) + fixture affordance proposals (25 %) + depth-2 world-model lookahead (4 x 6, fa | 28 | 1/22 = 4.5 % [0.8, 21.8] | 19 | 5.3 / 15.8 | -10.5 [-26.3, +0.0] | 0 / 2 | 0.500 | 1 / 3 of 19 |
| F2 | F1 + risk-neutral ranking on face-change goals (member mean, no disagreement penalty) | 30 | 3/22 = 13.6 % [4.7, 33.3] | 19 | 10.5 / 15.8 | -5.3 [-15.8, +0.0] | 0 / 1 | 1.000 | 2 / 3 of 19 |
| a1w | a1 + workspace keeping (round 2 debug): predicted end position near the table edge costs (w_edge_wm 1.0 per 5 cm beyond |x+0.10| 0.20 / |y| 0.24 m) +  | 165 | 53/110 = 48.2 % [39.1, 57.4] | 105 | 47.6 / 49.5 | -1.9 [-8.6, +4.8] | 6 / 8 | 0.791 | 5 / 8 of 41 |

### Follow-up after the benchmark: face-change development set (DEVFACE_33, 132 face trials, new scenes), against a1

Exploratory; decision rule declared at 05:12 (benchmark face trials only if Δ ≥ +5 pp on ≥ 60 pairs with discordant ≥ 2:1).

| controller | what it changes | records | SR over valid | paired n | ctrl / a1 (%) | Δ pp [95 %] | discordant | McNemar p |
|---|---|---|---|---|---|---|---|---|
| a1 | BUG FIX (flag arc_tip): rotation-following contacts rotate the tool's contact point about the pivot instead of the TCP (old: tool contact point off th | 132 | 16/95 = 16.8 % [10.6, 25.6] | — | — | — | — | — |
| a1n | a1 + risk-neutral ranking on face-change goals (member mean, no disagreement penalty); follow-up after the benchmark, face dev set | 132 | 17/102 = 16.7 % [10.7, 25.1] | 94 | 16.0 / 16.0 | +0.0 [-7.4, +7.4] | 7 / 7 | 1.000 |
| a1g | a1 + stable-face subgoal for two-tip flips (> 120 deg): first tilt onto an intermediate stable hull face; follow-up after the benchmark, face dev set | 132 | 16/97 = 16.5 % [10.4, 25.1] | 92 | 17.4 / 15.2 | +2.2 [-3.3, +7.6] | 4 / 2 | 0.688 |

## 3. World-model checks (play validation windows, free-running)

| model | all h1 | all h10 | contact h1 | contact h10 (object rotation ° / position cm) |
|---|---|---|---|---|
| W32 (Phase 3.2, width 512) | 0.91 / 0.11 | 6.10 / 0.71 | 1.86 / 0.20 | 8.67 / 1.10 |
| W33L (width 1024, same data) | 0.92 / 0.10 | 6.05 / 0.67 | 1.81 / 0.19 | 8.70 / 1.04 |
| W33e (tip windows sampled 20x) | 1.08 / 0.13 | 6.52 / 0.85 | 1.99 / 0.22 | 9.82 / 1.40 |
| W33c (cleaned data: <= 1 fixture, cut at drops, implausible removed; round 2) | 0.91 / 0.12 | 4.63 / 0.69 | 1.37 / 0.18 | 7.08 / 1.03 |

