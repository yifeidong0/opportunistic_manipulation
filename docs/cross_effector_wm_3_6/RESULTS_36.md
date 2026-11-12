# Phase 3.6 results

Generated 2026-11-12 01:18 CET at commit `29a5e0d5` by `scripts/v36/analyze36.py` from immutable records under `results/phase_3_6/eval/`. Counts with denominators; Wilson 95 % intervals; paired exact McNemar tests on common trials. Pending and partial work is marked; a partial controller is never reported as a full result. OURS = `ours36`; parents for the development ablations: ours36 -> ours36_w32, ours36_u -> ours36, ours36_e0 -> ours36_w32, ours36_e05 -> ours36_w32, ours36_nostage -> ours36_w32, ours36_legacyfilter -> ours36_w32, ours36_rand -> ours36_w32, pddm36 -> a2rk_ref, kpam36 -> a2rk_ref.

## Status

| set | controller | records | manifest | status |
|---|---|---|---|---|
| core | a2rk_ref | 879 | 1029 | partial (879 of 1029) |
| core | kpam36 | 147 | 1029 | partial (147 of 1029) |
| core | ours36 | 782 | 1029 | partial (782 of 1029) |
| core | ours36_gr | 252 | 1029 | partial (252 of 1029) |
| core | pddm36 | 14 | 1029 | partial (14 of 1029) |
| smoke | a2rk_ref | 288 | 288 | final |
| smoke | ours36 | 288 | 288 | final |
| smoke | ours36_e0 | 108 | 288 | partial (108 of 288) |
| smoke | ours36_gr | 288 | 288 | final |
| smoke | ours36_legacyfilter | 114 | 288 | partial (114 of 288) |
| smoke | ours36_nostage | 150 | 288 | partial (150 of 288) |
| smoke | ours36_u | 214 | 288 | partial (214 of 288) |
| smoke | ours36_w32 | 288 | 288 | final |
| cross_dev | ours36 | 281 | 999 | partial (281 of 999) |
| cross_test | ours36 | 250 | 500 | partial (250 of 500) |
| factorial | ours36 | 216 | 864 | partial (216 of 864) |
| core | all other controllers | 0 | 1029 | pending |
| smoke | all other controllers | 0 | 288 | pending |
| cross_dev | all other controllers | 0 | 999 | pending |
| cross_test | all other controllers | 0 | 500 | pending |
| deploy | all other controllers | 0 | 256 | pending |
| catalog | all other controllers | 0 | 206 | pending |
| factorial | all other controllers | 0 | 864 | pending |


## 1. Per set and controller (counts over records present; a subset is never a full result)

**CORE36** (manifest 1029 trials):

| controller | success | Wilson 95 % CI | invalid starts | objects lost | timeouts (failed, no reason) | workspace stops | unsafe force | mean plan_ms | pending | status |
|---|---|---|---|---|---|---|---|---|---|---|
| a2rk_ref | 560/879 = 63.7 % | [60.5, 66.8] | 91 | 144 | 142 | 32 | 1 | 430 | 150 | partial (879 of 1029) |
| kpam36 | 54/147 = 36.7 % | [29.4, 44.8] | 15 | 11 | 70 | 11 | 1 | 66 | 882 | partial (147 of 1029) |
| ours36 | 511/782 = 65.3 % | [61.9, 68.6] | 77 | 109 | 157 | 2 | 3 | 482 | 247 | partial (782 of 1029) |
| ours36_gr | 157/252 = 62.3 % | [56.2, 68.1] | 21 | 26 | 67 | 2 | 0 | 395 | 777 | partial (252 of 1029) |
| pddm36 | 3/14 = 21.4 % | [7.6, 47.6] | 1 | 0 | 7 | 3 | 1 | 1158 | 1015 | partial (14 of 1029) |

Pending (no records): ours36_e0, ours36_e05, ours36_legacyfilter, ours36_nostage, ours36_rand, ours36_u, ours36_w32


**SMOKE36** (manifest 288 trials):

| controller | success | Wilson 95 % CI | invalid starts | objects lost | timeouts (failed, no reason) | workspace stops | unsafe force | mean plan_ms | pending | status |
|---|---|---|---|---|---|---|---|---|---|---|
| a2rk_ref | 121/288 = 42.0 % | [36.5, 47.8] | 38 | 68 | 75 | 22 | 1 | 407 | 0 | final |
| ours36 | 133/288 = 46.2 % | [40.5, 52.0] | 39 | 39 | 111 | 3 | 1 | 370 | 0 | final |
| ours36_e0 | 53/108 = 49.1 % | [39.8, 58.4] | 19 | 20 | 34 | 0 | 0 | 435 | 180 | partial (108 of 288) |
| ours36_gr | 129/288 = 44.8 % | [39.2, 50.6] | 35 | 32 | 122 | 2 | 2 | 317 | 0 | final |
| ours36_legacyfilter | 53/114 = 46.5 % | [37.6, 55.6] | 20 | 8 | 44 | 6 | 2 | 411 | 174 | partial (114 of 288) |
| ours36_nostage | 63/150 = 42.0 % | [34.4, 50.0] | 24 | 14 | 67 | 3 | 2 | 384 | 138 | partial (150 of 288) |
| ours36_u | 99/214 = 46.3 % | [39.7, 52.9] | 33 | 26 | 84 | 1 | 3 | 373 | 74 | partial (214 of 288) |
| ours36_w32 | 127/288 = 44.1 % | [38.5, 49.9] | 39 | 37 | 120 | 3 | 0 | 394 | 0 | final |

Pending (no records): kpam36, ours36_e05, ours36_rand, pddm36


**CROSS_DEV36** (manifest 999 trials):

| controller | success | Wilson 95 % CI | invalid starts | objects lost | timeouts (failed, no reason) | workspace stops | unsafe force | mean plan_ms | pending | status |
|---|---|---|---|---|---|---|---|---|---|---|
| ours36 | 139/281 = 49.5 % | [43.7, 55.3] | 35 | 49 | 91 | 1 | 0 | 581 | 718 | partial (281 of 999) |

Pending (no records): a2rk_ref, kpam36, ours36_e0, ours36_e05, ours36_gr, ours36_legacyfilter, ours36_nostage, ours36_rand, ours36_u, ours36_w32, pddm36


**CROSS_TEST36** (manifest 500 trials):

| controller | success | Wilson 95 % CI | invalid starts | objects lost | timeouts (failed, no reason) | workspace stops | unsafe force | mean plan_ms | pending | status |
|---|---|---|---|---|---|---|---|---|---|---|
| ours36 | 144/250 = 57.6 % | [51.4, 63.6] | 19 | 34 | 70 | 1 | 0 | 542 | 250 | partial (250 of 500) |

Pending (no records): a2rk_ref, kpam36, ours36_e0, ours36_e05, ours36_gr, ours36_legacyfilter, ours36_nostage, ours36_rand, ours36_u, ours36_w32, pddm36


**DEPLOY36** (manifest 256 trials; deploy counts the records present per controller directory, see section 7 for the per-arm denominators):

pending (no records)

**CATALOG36** (manifest 206 trials):

pending (no records)

**FACTORIAL36** (manifest 864 trials; factorial ids are <base_id>__<cond> for the 3 derived conditions):

| controller | success | Wilson 95 % CI | invalid starts | objects lost | timeouts (failed, no reason) | workspace stops | unsafe force | mean plan_ms | pending | status |
|---|---|---|---|---|---|---|---|---|---|---|
| ours36 | 142/216 = 65.7 % | [59.2, 71.7] | 11 | 14 | 59 | 1 | 0 | 497 | 648 | partial (216 of 864) |

Pending (no records): a2rk_ref, kpam36, ours36_e0, ours36_e05, ours36_gr, ours36_legacyfilter, ours36_nostage, ours36_rand, ours36_u, ours36_w32, pddm36


## 2. CORE36: paired comparisons against the reference (a2rk_ref) on common trials

**Paired kpam36 vs a2rk_ref (CORE36, kpam36 partial (147 of 1029), 123 common trials):** kpam36 40/123 = 32.5 % vs a2rk_ref 76/123 = 61.8 %; Δ -29.3 pp; discordant 4/40; exact McNemar p = < 0.001.

| by | level | n | kpam36 | a2rk_ref | Δ pp | discordant A/B | McNemar p |
|---|---|---|---|---|---|---|---|
| family/stratum | reorientation/face | 20 | 0/20 = 0.0 % | 6/20 = 30.0 % | -30.0 | 0/6 | 0.031 |
| family/stratum | reorientation/yaw | 16 | 8/16 = 50.0 % | 12/16 = 75.0 % | -25.0 | 1/5 | 0.219 |
| family/stratum | repose/face | 22 | 0/22 = 0.0 % | 8/22 = 36.4 % | -36.4 | 0/8 | 0.008 |
| family/stratum | repose/yaw | 22 | 1/22 = 4.5 % | 12/22 = 54.5 % | -50.0 | 1/12 | 0.003 |
| family/stratum | reposition/None | 43 | 31/43 = 72.1 % | 38/43 = 88.4 % | -16.3 | 2/9 | 0.065 |
| constraint | low_block | 15 | 6/15 = 40.0 % | 10/15 = 66.7 % | -26.7 | 0/4 | 0.125 |
| constraint | low_rail | 5 | 2/5 = 40.0 % | 5/5 = 100.0 % | -60.0 | 0/3 | 0.250 |
| constraint | low_step | 31 | 11/31 = 35.5 % | 18/31 = 58.1 % | -22.6 | 1/8 | 0.039 |
| constraint | low_wall | 36 | 11/36 = 30.6 % | 21/36 = 58.3 % | -27.8 | 1/11 | 0.006 |
| constraint | none | 36 | 10/36 = 27.8 % | 22/36 = 61.1 % | -33.3 | 2/14 | 0.004 |
| height_mm | 0 | 36 | 10/36 = 27.8 % | 22/36 = 61.1 % | -33.3 | 2/14 | 0.004 |
| height_mm | 2 | 24 | 10/24 = 41.7 % | 18/24 = 75.0 % | -33.3 | 1/9 | 0.021 |
| height_mm | 5 | 25 | 7/25 = 28.0 % | 12/25 = 48.0 % | -20.0 | 0/5 | 0.062 |
| height_mm | 8 | 18 | 8/18 = 44.4 % | 13/18 = 72.2 % | -27.8 | 0/5 | 0.062 |
| height_mm | 10 | 20 | 5/20 = 25.0 % | 11/20 = 55.0 % | -30.0 | 1/7 | 0.070 |
| height/min-extent | 0.1-0.3 | 33 | 10/33 = 30.3 % | 20/33 = 60.6 % | -30.3 | 0/10 | 0.002 |
| height/min-extent | < 0.1 | 85 | 28/85 = 32.9 % | 52/85 = 61.2 % | -28.2 | 4/28 | < 0.001 |
| height/min-extent | > 0.3 | 5 | 2/5 = 40.0 % | 4/5 = 80.0 % | -40.0 | 0/2 | 0.500 |
| target category | block | 20 | 6/20 = 30.0 % | 14/20 = 70.0 % | -40.0 | 0/8 | 0.008 |
| target category | bottle | 5 | 0/5 = 0.0 % | 3/5 = 60.0 % | -60.0 | 0/3 | 0.250 |
| target category | box | 41 | 14/41 = 34.1 % | 29/41 = 70.7 % | -36.6 | 0/15 | < 0.001 |
| target category | container | 14 | 3/14 = 21.4 % | 7/14 = 50.0 % | -28.6 | 0/4 | 0.125 |
| target category | figure_toy | 30 | 16/30 = 53.3 % | 17/30 = 56.7 % | -3.3 | 4/5 | 1.000 |
| target category | vehicle_toy | 13 | 1/13 = 7.7 % | 6/13 = 46.2 % | -38.5 | 0/5 | 0.062 |
| tool | 004_sugar_box | 3 | 2/3 = 66.7 % | 3/3 = 100.0 % | -33.3 | 0/1 | 1.000 |
| tool | 005_tomato_soup_can | 2 | 0/2 = 0.0 % | 0/2 = 0.0 % | +0.0 | 0/0 | 1.000 |
| tool | 007_tuna_fish_can | 4 | 0/4 = 0.0 % | 3/4 = 75.0 % | -75.0 | 0/3 | 0.250 |
| tool | 011_banana | 4 | 2/4 = 50.0 % | 4/4 = 100.0 % | -50.0 | 0/2 | 0.500 |
| tool | 013_apple | 2 | 0/2 = 0.0 % | 2/2 = 100.0 % | -100.0 | 0/2 | 0.500 |
| tool | 026_sponge | 3 | 0/3 = 0.0 % | 2/3 = 66.7 % | -66.7 | 0/2 | 0.500 |
| tool | 030_fork | 5 | 2/5 = 40.0 % | 5/5 = 100.0 % | -60.0 | 0/3 | 0.250 |
| tool | 031_spoon | 1 | 0/1 = 0.0 % | 1/1 = 100.0 % | -100.0 | 0/1 | 1.000 |
| tool | 032_knife | 15 | 4/15 = 26.7 % | 11/15 = 73.3 % | -46.7 | 0/7 | 0.016 |
| tool | 037_scissors | 16 | 7/16 = 43.8 % | 7/16 = 43.8 % | +0.0 | 1/1 | 1.000 |
| tool | 040_large_marker | 6 | 1/6 = 16.7 % | 3/6 = 50.0 % | -33.3 | 0/2 | 0.500 |
| tool | 042_adjustable_wrench | 2 | 1/2 = 50.0 % | 1/2 = 50.0 % | +0.0 | 1/1 | 1.000 |
| tool | 043_phillips_screwdriver | 2 | 1/2 = 50.0 % | 1/2 = 50.0 % | +0.0 | 0/0 | 1.000 |
| tool | 044_flat_screwdriver | 4 | 2/4 = 50.0 % | 3/4 = 75.0 % | -25.0 | 0/1 | 1.000 |
| tool | 050_medium_clamp | 4 | 1/4 = 25.0 % | 1/4 = 25.0 % | +0.0 | 1/1 | 1.000 |
| tool | 051_large_clamp | 15 | 9/15 = 60.0 % | 10/15 = 66.7 % | -6.7 | 1/2 | 1.000 |
| tool | 055_baseball | 16 | 4/16 = 25.0 % | 13/16 = 81.2 % | -56.2 | 0/9 | 0.004 |
| tool | 056_tennis_ball | 5 | 1/5 = 20.0 % | 1/5 = 20.0 % | +0.0 | 0/0 | 1.000 |
| tool | 072-b_toy_airplane | 14 | 3/14 = 21.4 % | 5/14 = 35.7 % | -14.3 | 0/2 | 0.500 |
| cell.fixtures | id | 46 | 18/46 = 39.1 % | 30/46 = 65.2 % | -26.1 | 1/13 | 0.002 |
| cell.fixtures | none | 36 | 10/36 = 27.8 % | 22/36 = 61.1 % | -33.3 | 2/14 | 0.004 |
| cell.fixtures | ood | 41 | 12/41 = 29.3 % | 24/41 = 58.5 % | -29.3 | 1/13 | 0.002 |
| cell.target | test | 77 | 26/77 = 33.8 % | 43/77 = 55.8 % | -22.1 | 4/21 | < 0.001 |
| cell.target | train | 46 | 14/46 = 30.4 % | 33/46 = 71.7 % | -41.3 | 0/19 | < 0.001 |
| cell.tool | test | 76 | 27/76 = 35.5 % | 46/76 = 60.5 % | -25.0 | 2/21 | < 0.001 |
| cell.tool | train | 47 | 13/47 = 27.7 % | 30/47 = 63.8 % | -36.2 | 2/19 | < 0.001 |


**Paired ours36 vs a2rk_ref (CORE36, ours36 partial (782 of 1029), 782 common trials):** ours36 511/782 = 65.3 % vs a2rk_ref 495/782 = 63.3 %; Δ +2.0 pp; discordant 56/40; exact McNemar p = 0.125.

| by | level | n | ours36 | a2rk_ref | Δ pp | discordant A/B | McNemar p |
|---|---|---|---|---|---|---|---|
| family/stratum | reorientation/face | 118 | 27/118 = 22.9 % | 31/118 = 26.3 % | -3.4 | 6/10 | 0.454 |
| family/stratum | reorientation/yaw | 134 | 116/134 = 86.6 % | 112/134 = 83.6 % | +3.0 | 10/6 | 0.454 |
| family/stratum | repose/face | 126 | 30/126 = 23.8 % | 29/126 = 23.0 % | +0.8 | 7/6 | 1.000 |
| family/stratum | repose/yaw | 138 | 81/138 = 58.7 % | 76/138 = 55.1 % | +3.6 | 19/14 | 0.487 |
| family/stratum | reposition/None | 266 | 257/266 = 96.6 % | 247/266 = 92.9 % | +3.8 | 14/4 | 0.031 |
| constraint | low_block | 103 | 68/103 = 66.0 % | 67/103 = 65.0 % | +1.0 | 6/5 | 1.000 |
| constraint | low_rail | 40 | 27/40 = 67.5 % | 25/40 = 62.5 % | +5.0 | 2/0 | 0.500 |
| constraint | low_step | 178 | 121/178 = 68.0 % | 113/178 = 63.5 % | +4.5 | 18/10 | 0.185 |
| constraint | low_wall | 208 | 132/208 = 63.5 % | 131/208 = 63.0 % | +0.5 | 13/12 | 1.000 |
| constraint | none | 253 | 163/253 = 64.4 % | 159/253 = 62.8 % | +1.6 | 17/13 | 0.585 |
| height_mm | 0 | 253 | 163/253 = 64.4 % | 159/253 = 62.8 % | +1.6 | 17/13 | 0.585 |
| height_mm | 2 | 149 | 118/149 = 79.2 % | 116/149 = 77.9 % | +1.3 | 12/10 | 0.832 |
| height_mm | 5 | 136 | 66/136 = 48.5 % | 64/136 = 47.1 % | +1.5 | 10/8 | 0.815 |
| height_mm | 8 | 129 | 103/129 = 79.8 % | 95/129 = 73.6 % | +6.2 | 14/6 | 0.115 |
| height_mm | 10 | 115 | 61/115 = 53.0 % | 61/115 = 53.0 % | +0.0 | 3/3 | 1.000 |
| height/min-extent | 0.1-0.3 | 232 | 157/232 = 67.7 % | 144/232 = 62.1 % | +5.6 | 19/6 | 0.015 |
| height/min-extent | < 0.1 | 531 | 342/531 = 64.4 % | 339/531 = 63.8 % | +0.6 | 37/34 | 0.813 |
| height/min-extent | > 0.3 | 19 | 12/19 = 63.2 % | 12/19 = 63.2 % | +0.0 | 0/0 | 1.000 |
| target category | block | 131 | 84/131 = 64.1 % | 84/131 = 64.1 % | +0.0 | 8/8 | 1.000 |
| target category | bottle | 46 | 32/46 = 69.6 % | 28/46 = 60.9 % | +8.7 | 6/2 | 0.289 |
| target category | box | 227 | 146/227 = 64.3 % | 139/227 = 61.2 % | +3.1 | 19/12 | 0.281 |
| target category | container | 72 | 48/72 = 66.7 % | 43/72 = 59.7 % | +6.9 | 8/3 | 0.227 |
| target category | figure_toy | 195 | 120/195 = 61.5 % | 119/195 = 61.0 % | +0.5 | 7/6 | 1.000 |
| target category | vehicle_toy | 111 | 81/111 = 73.0 % | 82/111 = 73.9 % | -0.9 | 8/9 | 1.000 |
| tool | 004_sugar_box | 25 | 19/25 = 76.0 % | 18/25 = 72.0 % | +4.0 | 1/0 | 1.000 |
| tool | 005_tomato_soup_can | 26 | 7/26 = 26.9 % | 8/26 = 30.8 % | -3.8 | 0/1 | 1.000 |
| tool | 007_tuna_fish_can | 27 | 17/27 = 63.0 % | 17/27 = 63.0 % | +0.0 | 1/1 | 1.000 |
| tool | 011_banana | 29 | 16/29 = 55.2 % | 17/29 = 58.6 % | -3.4 | 1/2 | 1.000 |
| tool | 013_apple | 22 | 11/22 = 50.0 % | 13/22 = 59.1 % | -9.1 | 0/2 | 0.500 |
| tool | 026_sponge | 25 | 15/25 = 60.0 % | 15/25 = 60.0 % | +0.0 | 2/2 | 1.000 |
| tool | 030_fork | 27 | 20/27 = 74.1 % | 21/27 = 77.8 % | -3.7 | 1/2 | 1.000 |
| tool | 031_spoon | 23 | 18/23 = 78.3 % | 18/23 = 78.3 % | +0.0 | 1/1 | 1.000 |
| tool | 032_knife | 87 | 62/87 = 71.3 % | 59/87 = 67.8 % | +3.4 | 9/6 | 0.607 |
| tool | 037_scissors | 85 | 61/85 = 71.8 % | 59/85 = 69.4 % | +2.4 | 6/4 | 0.754 |
| tool | 040_large_marker | 26 | 19/26 = 73.1 % | 16/26 = 61.5 % | +11.5 | 4/1 | 0.375 |
| tool | 042_adjustable_wrench | 31 | 20/31 = 64.5 % | 18/31 = 58.1 % | +6.5 | 3/1 | 0.625 |
| tool | 043_phillips_screwdriver | 28 | 14/28 = 50.0 % | 13/28 = 46.4 % | +3.6 | 2/1 | 1.000 |
| tool | 044_flat_screwdriver | 21 | 15/21 = 71.4 % | 17/21 = 81.0 % | -9.5 | 1/3 | 0.625 |
| tool | 050_medium_clamp | 30 | 18/30 = 60.0 % | 18/30 = 60.0 % | +0.0 | 2/2 | 1.000 |
| tool | 051_large_clamp | 76 | 48/76 = 63.2 % | 49/76 = 64.5 % | -1.3 | 5/6 | 1.000 |
| tool | 055_baseball | 73 | 57/73 = 78.1 % | 51/73 = 69.9 % | +8.2 | 8/2 | 0.109 |
| tool | 056_tennis_ball | 26 | 15/26 = 57.7 % | 13/26 = 50.0 % | +7.7 | 2/0 | 0.500 |
| tool | 065-a_cups | 22 | 18/22 = 81.8 % | 18/22 = 81.8 % | +0.0 | 0/0 | 1.000 |
| tool | 072-b_toy_airplane | 73 | 41/73 = 56.2 % | 37/73 = 50.7 % | +5.5 | 7/3 | 0.344 |
| cell.fixtures | id | 262 | 165/262 = 63.0 % | 163/262 = 62.2 % | +0.8 | 18/16 | 0.864 |
| cell.fixtures | none | 253 | 163/253 = 64.4 % | 159/253 = 62.8 % | +1.6 | 17/13 | 0.585 |
| cell.fixtures | ood | 267 | 183/267 = 68.5 % | 173/267 = 64.8 % | +3.7 | 21/11 | 0.110 |
| cell.target | test | 388 | 253/388 = 65.2 % | 239/388 = 61.6 % | +3.6 | 28/14 | 0.044 |
| cell.target | train | 394 | 258/394 = 65.5 % | 256/394 = 65.0 % | +0.5 | 28/26 | 0.892 |
| cell.tool | test | 394 | 269/394 = 68.3 % | 255/394 = 64.7 % | +3.6 | 35/21 | 0.081 |
| cell.tool | train | 388 | 242/388 = 62.4 % | 240/388 = 61.9 % | +0.5 | 21/19 | 0.875 |


**Paired ours36_gr vs a2rk_ref (CORE36, ours36_gr partial (252 of 1029), 252 common trials):** ours36_gr 157/252 = 62.3 % vs a2rk_ref 154/252 = 61.1 %; Δ +1.2 pp; discordant 16/13; exact McNemar p = 0.711.

| by | level | n | ours36_gr | a2rk_ref | Δ pp | discordant A/B | McNemar p |
|---|---|---|---|---|---|---|---|
| family/stratum | reorientation/face | 44 | 11/44 = 25.0 % | 11/44 = 25.0 % | +0.0 | 2/2 | 1.000 |
| family/stratum | reorientation/yaw | 34 | 27/34 = 79.4 % | 29/34 = 85.3 % | -5.9 | 1/3 | 0.625 |
| family/stratum | repose/face | 45 | 9/45 = 20.0 % | 11/45 = 24.4 % | -4.4 | 2/4 | 0.688 |
| family/stratum | repose/yaw | 42 | 25/42 = 59.5 % | 22/42 = 52.4 % | +7.1 | 6/3 | 0.508 |
| family/stratum | reposition/None | 87 | 85/87 = 97.7 % | 81/87 = 93.1 % | +4.6 | 5/1 | 0.219 |
| constraint | low_block | 32 | 19/32 = 59.4 % | 19/32 = 59.4 % | +0.0 | 2/2 | 1.000 |
| constraint | low_rail | 13 | 9/13 = 69.2 % | 9/13 = 69.2 % | +0.0 | 0/0 | 1.000 |
| constraint | low_step | 52 | 33/52 = 63.5 % | 32/52 = 61.5 % | +1.9 | 5/4 | 1.000 |
| constraint | low_wall | 73 | 44/73 = 60.3 % | 43/73 = 58.9 % | +1.4 | 6/5 | 1.000 |
| constraint | none | 82 | 52/82 = 63.4 % | 51/82 = 62.2 % | +1.2 | 3/2 | 1.000 |
| height_mm | 0 | 82 | 52/82 = 63.4 % | 51/82 = 62.2 % | +1.2 | 3/2 | 1.000 |
| height_mm | 2 | 42 | 34/42 = 81.0 % | 33/42 = 78.6 % | +2.4 | 4/3 | 1.000 |
| height_mm | 5 | 47 | 22/47 = 46.8 % | 20/47 = 42.6 % | +4.3 | 3/1 | 0.625 |
| height_mm | 8 | 34 | 26/34 = 76.5 % | 25/34 = 73.5 % | +2.9 | 3/2 | 1.000 |
| height_mm | 10 | 47 | 23/47 = 48.9 % | 25/47 = 53.2 % | -4.3 | 3/5 | 0.727 |
| height/min-extent | 0.1-0.3 | 70 | 46/70 = 65.7 % | 44/70 = 62.9 % | +2.9 | 5/3 | 0.727 |
| height/min-extent | < 0.1 | 172 | 107/172 = 62.2 % | 104/172 = 60.5 % | +1.7 | 11/8 | 0.648 |
| height/min-extent | > 0.3 | 10 | 4/10 = 40.0 % | 6/10 = 60.0 % | -20.0 | 0/2 | 0.500 |
| target category | block | 50 | 29/50 = 58.0 % | 31/50 = 62.0 % | -4.0 | 1/3 | 0.625 |
| target category | bottle | 11 | 7/11 = 63.6 % | 6/11 = 54.5 % | +9.1 | 2/1 | 1.000 |
| target category | box | 69 | 50/69 = 72.5 % | 47/69 = 68.1 % | +4.3 | 7/4 | 0.549 |
| target category | container | 26 | 15/26 = 57.7 % | 17/26 = 65.4 % | -7.7 | 0/2 | 0.500 |
| target category | figure_toy | 57 | 32/57 = 56.1 % | 30/57 = 52.6 % | +3.5 | 3/1 | 0.625 |
| target category | vehicle_toy | 39 | 24/39 = 61.5 % | 23/39 = 59.0 % | +2.6 | 3/2 | 1.000 |
| tool | 004_sugar_box | 8 | 7/8 = 87.5 % | 7/8 = 87.5 % | +0.0 | 0/0 | 1.000 |
| tool | 005_tomato_soup_can | 4 | 1/4 = 25.0 % | 1/4 = 25.0 % | +0.0 | 0/0 | 1.000 |
| tool | 007_tuna_fish_can | 10 | 4/10 = 40.0 % | 4/10 = 40.0 % | +0.0 | 0/0 | 1.000 |
| tool | 011_banana | 9 | 5/9 = 55.6 % | 7/9 = 77.8 % | -22.2 | 0/2 | 0.500 |
| tool | 013_apple | 9 | 7/9 = 77.8 % | 7/9 = 77.8 % | +0.0 | 0/0 | 1.000 |
| tool | 026_sponge | 9 | 4/9 = 44.4 % | 4/9 = 44.4 % | +0.0 | 1/1 | 1.000 |
| tool | 030_fork | 9 | 7/9 = 77.8 % | 7/9 = 77.8 % | +0.0 | 0/0 | 1.000 |
| tool | 031_spoon | 5 | 3/5 = 60.0 % | 4/5 = 80.0 % | -20.0 | 0/1 | 1.000 |
| tool | 032_knife | 25 | 16/25 = 64.0 % | 17/25 = 68.0 % | -4.0 | 1/2 | 1.000 |
| tool | 037_scissors | 25 | 15/25 = 60.0 % | 14/25 = 56.0 % | +4.0 | 2/1 | 1.000 |
| tool | 040_large_marker | 9 | 6/9 = 66.7 % | 5/9 = 55.6 % | +11.1 | 1/0 | 1.000 |
| tool | 042_adjustable_wrench | 10 | 6/10 = 60.0 % | 5/10 = 50.0 % | +10.0 | 1/0 | 1.000 |
| tool | 043_phillips_screwdriver | 14 | 6/14 = 42.9 % | 6/14 = 42.9 % | +0.0 | 1/1 | 1.000 |
| tool | 044_flat_screwdriver | 10 | 7/10 = 70.0 % | 7/10 = 70.0 % | +0.0 | 1/1 | 1.000 |
| tool | 050_medium_clamp | 8 | 4/8 = 50.0 % | 5/8 = 62.5 % | -12.5 | 1/2 | 1.000 |
| tool | 051_large_clamp | 28 | 19/28 = 67.9 % | 18/28 = 64.3 % | +3.6 | 2/1 | 1.000 |
| tool | 055_baseball | 24 | 19/24 = 79.2 % | 20/24 = 83.3 % | -4.2 | 0/1 | 1.000 |
| tool | 056_tennis_ball | 7 | 4/7 = 57.1 % | 3/7 = 42.9 % | +14.3 | 1/0 | 1.000 |
| tool | 065-a_cups | 5 | 5/5 = 100.0 % | 5/5 = 100.0 % | +0.0 | 0/0 | 1.000 |
| tool | 072-b_toy_airplane | 24 | 12/24 = 50.0 % | 8/24 = 33.3 % | +16.7 | 4/0 | 0.125 |
| cell.fixtures | id | 84 | 51/84 = 60.7 % | 55/84 = 65.5 % | -4.8 | 6/10 | 0.454 |
| cell.fixtures | none | 82 | 52/82 = 63.4 % | 51/82 = 62.2 % | +1.2 | 3/2 | 1.000 |
| cell.fixtures | ood | 86 | 54/86 = 62.8 % | 48/86 = 55.8 % | +7.0 | 7/1 | 0.070 |
| cell.target | test | 132 | 82/132 = 62.1 % | 78/132 = 59.1 % | +3.0 | 12/8 | 0.503 |
| cell.target | train | 120 | 75/120 = 62.5 % | 76/120 = 63.3 % | -0.8 | 4/5 | 1.000 |
| cell.tool | test | 126 | 81/126 = 64.3 % | 77/126 = 61.1 % | +3.2 | 9/5 | 0.424 |
| cell.tool | train | 126 | 76/126 = 60.3 % | 77/126 = 61.1 % | -0.8 | 7/8 | 1.000 |


**Paired pddm36 vs a2rk_ref (CORE36, pddm36 partial (14 of 1029), 13 common trials):** pddm36 3/13 = 23.1 % vs a2rk_ref 10/13 = 76.9 %; Δ -53.8 pp; discordant 0/7; exact McNemar p = 0.016.

| by | level | n | pddm36 | a2rk_ref | Δ pp | discordant A/B | McNemar p |
|---|---|---|---|---|---|---|---|
| family/stratum | reorientation/face | 1 | 0/1 = 0.0 % | 1/1 = 100.0 % | -100.0 | 0/1 | 1.000 |
| family/stratum | reorientation/yaw | 3 | 0/3 = 0.0 % | 3/3 = 100.0 % | -100.0 | 0/3 | 0.250 |
| family/stratum | repose/yaw | 4 | 0/4 = 0.0 % | 1/4 = 25.0 % | -25.0 | 0/1 | 1.000 |
| family/stratum | reposition/None | 5 | 3/5 = 60.0 % | 5/5 = 100.0 % | -40.0 | 0/2 | 0.500 |
| constraint | low_block | 1 | 0/1 = 0.0 % | 1/1 = 100.0 % | -100.0 | 0/1 | 1.000 |
| constraint | low_rail | 1 | 0/1 = 0.0 % | 1/1 = 100.0 % | -100.0 | 0/1 | 1.000 |
| constraint | low_step | 8 | 3/8 = 37.5 % | 5/8 = 62.5 % | -25.0 | 0/2 | 0.500 |
| constraint | low_wall | 3 | 0/3 = 0.0 % | 3/3 = 100.0 % | -100.0 | 0/3 | 0.250 |
| height_mm | 2 | 5 | 2/5 = 40.0 % | 4/5 = 80.0 % | -40.0 | 0/2 | 0.500 |
| height_mm | 5 | 1 | 0/1 = 0.0 % | 1/1 = 100.0 % | -100.0 | 0/1 | 1.000 |
| height_mm | 8 | 6 | 1/6 = 16.7 % | 4/6 = 66.7 % | -50.0 | 0/3 | 0.250 |
| height_mm | 10 | 1 | 0/1 = 0.0 % | 1/1 = 100.0 % | -100.0 | 0/1 | 1.000 |
| height/min-extent | 0.1-0.3 | 4 | 0/4 = 0.0 % | 2/4 = 50.0 % | -50.0 | 0/2 | 0.500 |
| height/min-extent | < 0.1 | 9 | 3/9 = 33.3 % | 8/9 = 88.9 % | -55.6 | 0/5 | 0.062 |
| target category | block | 1 | 1/1 = 100.0 % | 1/1 = 100.0 % | +0.0 | 0/0 | 1.000 |
| target category | bottle | 1 | 0/1 = 0.0 % | 0/1 = 0.0 % | +0.0 | 0/0 | 1.000 |
| target category | box | 5 | 0/5 = 0.0 % | 4/5 = 80.0 % | -80.0 | 0/4 | 0.125 |
| target category | container | 1 | 0/1 = 0.0 % | 1/1 = 100.0 % | -100.0 | 0/1 | 1.000 |
| target category | figure_toy | 4 | 2/4 = 50.0 % | 4/4 = 100.0 % | -50.0 | 0/2 | 0.500 |
| target category | vehicle_toy | 1 | 0/1 = 0.0 % | 0/1 = 0.0 % | +0.0 | 0/0 | 1.000 |
| tool | 032_knife | 1 | 0/1 = 0.0 % | 1/1 = 100.0 % | -100.0 | 0/1 | 1.000 |
| tool | 037_scissors | 2 | 2/2 = 100.0 % | 2/2 = 100.0 % | +0.0 | 0/0 | 1.000 |
| tool | 051_large_clamp | 2 | 0/2 = 0.0 % | 1/2 = 50.0 % | -50.0 | 0/1 | 1.000 |
| tool | 055_baseball | 4 | 0/4 = 0.0 % | 4/4 = 100.0 % | -100.0 | 0/4 | 0.125 |
| tool | 072-b_toy_airplane | 4 | 1/4 = 25.0 % | 2/4 = 50.0 % | -25.0 | 0/1 | 1.000 |
| cell.fixtures | id | 13 | 3/13 = 23.1 % | 10/13 = 76.9 % | -53.8 | 0/7 | 0.016 |
| cell.target | test | 13 | 3/13 = 23.1 % | 10/13 = 76.9 % | -53.8 | 0/7 | 0.016 |
| cell.tool | test | 13 | 3/13 = 23.1 % | 10/13 = 76.9 % | -53.8 | 0/7 | 0.016 |


**a2rk_ref alone on CORE36 (partial (879 of 1029)):**

| by | level | a2rk_ref success | 95 % CI |
|---|---|---|---|
| family/stratum | reorientation/face | 33/129 = 25.6 % | [18.8, 33.7] |
| family/stratum | reorientation/yaw | 131/156 = 84.0 % | [77.4, 88.9] |
| family/stratum | repose/face | 31/136 = 22.8 % | [16.5, 30.5] |
| family/stratum | repose/yaw | 87/157 = 55.4 % | [47.6, 63.0] |
| family/stratum | reposition/None | 278/301 = 92.4 % | [88.8, 94.9] |
| constraint | low_block | 72/113 = 63.7 % | [54.5, 72.0] |
| constraint | low_rail | 30/47 = 63.8 % | [49.5, 76.0] |
| constraint | low_step | 126/198 = 63.6 % | [56.7, 70.0] |
| constraint | low_wall | 148/233 = 63.5 % | [57.2, 69.4] |
| constraint | none | 184/288 = 63.9 % | [58.2, 69.2] |
| height_mm | 0 | 184/288 = 63.9 % | [58.2, 69.2] |
| height_mm | 2 | 129/168 = 76.8 % | [69.8, 82.5] |
| height_mm | 5 | 74/154 = 48.1 % | [40.3, 55.9] |
| height_mm | 8 | 108/145 = 74.5 % | [66.8, 80.9] |
| height_mm | 10 | 65/124 = 52.4 % | [43.7, 61.0] |
| height/min-extent | 0.1-0.3 | 161/259 = 62.2 % | [56.1, 67.9] |
| height/min-extent | < 0.1 | 385/599 = 64.3 % | [60.4, 68.0] |
| height/min-extent | > 0.3 | 14/21 = 66.7 % | [45.4, 82.8] |
| target category | block | 99/153 = 64.7 % | [56.9, 71.8] |
| target category | bottle | 31/49 = 63.3 % | [49.3, 75.3] |
| target category | box | 152/251 = 60.6 % | [54.4, 66.4] |
| target category | container | 53/83 = 63.9 % | [53.1, 73.4] |
| target category | figure_toy | 133/214 = 62.1 % | [55.5, 68.4] |
| target category | vehicle_toy | 92/129 = 71.3 % | [63.0, 78.4] |
| tool | 004_sugar_box | 20/28 = 71.4 % | [52.9, 84.7] |
| tool | 005_tomato_soup_can | 9/28 = 32.1 % | [17.9, 50.7] |
| tool | 007_tuna_fish_can | 19/31 = 61.3 % | [43.8, 76.3] |
| tool | 011_banana | 22/35 = 62.9 % | [46.3, 76.8] |
| tool | 013_apple | 16/26 = 61.5 % | [42.5, 77.6] |
| tool | 026_sponge | 18/29 = 62.1 % | [44.0, 77.3] |
| tool | 030_fork | 22/29 = 75.9 % | [57.9, 87.8] |
| tool | 031_spoon | 20/26 = 76.9 % | [57.9, 89.0] |
| tool | 032_knife | 65/97 = 67.0 % | [57.2, 75.6] |
| tool | 037_scissors | 65/97 = 67.0 % | [57.2, 75.6] |
| tool | 040_large_marker | 16/27 = 59.3 % | [40.7, 75.5] |
| tool | 042_adjustable_wrench | 18/31 = 58.1 % | [40.8, 73.6] |
| tool | 043_phillips_screwdriver | 14/30 = 46.7 % | [30.2, 63.9] |
| tool | 044_flat_screwdriver | 20/24 = 83.3 % | [64.1, 93.3] |
| tool | 050_medium_clamp | 20/33 = 60.6 % | [43.7, 75.3] |
| tool | 051_large_clamp | 54/83 = 65.1 % | [54.3, 74.4] |
| tool | 055_baseball | 63/90 = 70.0 % | [59.9, 78.5] |
| tool | 056_tennis_ball | 15/29 = 51.7 % | [34.4, 68.6] |
| tool | 065-a_cups | 19/23 = 82.6 % | [62.9, 93.0] |
| tool | 072-b_toy_airplane | 45/83 = 54.2 % | [43.5, 64.5] |
| cell.fixtures | id | 182/289 = 63.0 % | [57.3, 68.3] |
| cell.fixtures | none | 184/288 = 63.9 % | [58.2, 69.2] |
| cell.fixtures | ood | 194/302 = 64.2 % | [58.7, 69.4] |
| cell.target | test | 273/435 = 62.8 % | [58.1, 67.2] |
| cell.target | train | 287/444 = 64.6 % | [60.1, 68.9] |
| cell.tool | test | 292/450 = 64.9 % | [60.4, 69.2] |
| cell.tool | train | 268/429 = 62.5 % | [57.8, 66.9] |


**ours36 alone on CORE36 (partial (782 of 1029)):**

| by | level | ours36 success | 95 % CI |
|---|---|---|---|
| family/stratum | reorientation/face | 27/118 = 22.9 % | [16.2, 31.2] |
| family/stratum | reorientation/yaw | 116/134 = 86.6 % | [79.8, 91.3] |
| family/stratum | repose/face | 30/126 = 23.8 % | [17.2, 32.0] |
| family/stratum | repose/yaw | 81/138 = 58.7 % | [50.4, 66.6] |
| family/stratum | reposition/None | 257/266 = 96.6 % | [93.7, 98.2] |
| constraint | low_block | 68/103 = 66.0 % | [56.4, 74.4] |
| constraint | low_rail | 27/40 = 67.5 % | [52.0, 79.9] |
| constraint | low_step | 121/178 = 68.0 % | [60.8, 74.4] |
| constraint | low_wall | 132/208 = 63.5 % | [56.7, 69.7] |
| constraint | none | 163/253 = 64.4 % | [58.4, 70.1] |
| height_mm | 0 | 163/253 = 64.4 % | [58.4, 70.1] |
| height_mm | 2 | 118/149 = 79.2 % | [72.0, 84.9] |
| height_mm | 5 | 66/136 = 48.5 % | [40.3, 56.9] |
| height_mm | 8 | 103/129 = 79.8 % | [72.1, 85.9] |
| height_mm | 10 | 61/115 = 53.0 % | [44.0, 61.9] |
| height/min-extent | 0.1-0.3 | 157/232 = 67.7 % | [61.4, 73.4] |
| height/min-extent | < 0.1 | 342/531 = 64.4 % | [60.2, 68.4] |
| height/min-extent | > 0.3 | 12/19 = 63.2 % | [41.0, 80.9] |
| target category | block | 84/131 = 64.1 % | [55.6, 71.8] |
| target category | bottle | 32/46 = 69.6 % | [55.2, 80.9] |
| target category | box | 146/227 = 64.3 % | [57.9, 70.3] |
| target category | container | 48/72 = 66.7 % | [55.2, 76.5] |
| target category | figure_toy | 120/195 = 61.5 % | [54.5, 68.1] |
| target category | vehicle_toy | 81/111 = 73.0 % | [64.0, 80.4] |
| tool | 004_sugar_box | 19/25 = 76.0 % | [56.6, 88.5] |
| tool | 005_tomato_soup_can | 7/26 = 26.9 % | [13.7, 46.1] |
| tool | 007_tuna_fish_can | 17/27 = 63.0 % | [44.2, 78.5] |
| tool | 011_banana | 16/29 = 55.2 % | [37.5, 71.6] |
| tool | 013_apple | 11/22 = 50.0 % | [30.7, 69.3] |
| tool | 026_sponge | 15/25 = 60.0 % | [40.7, 76.6] |
| tool | 030_fork | 20/27 = 74.1 % | [55.3, 86.8] |
| tool | 031_spoon | 18/23 = 78.3 % | [58.1, 90.3] |
| tool | 032_knife | 62/87 = 71.3 % | [61.0, 79.7] |
| tool | 037_scissors | 61/85 = 71.8 % | [61.4, 80.2] |
| tool | 040_large_marker | 19/26 = 73.1 % | [53.9, 86.3] |
| tool | 042_adjustable_wrench | 20/31 = 64.5 % | [46.9, 78.9] |
| tool | 043_phillips_screwdriver | 14/28 = 50.0 % | [32.6, 67.4] |
| tool | 044_flat_screwdriver | 15/21 = 71.4 % | [50.0, 86.2] |
| tool | 050_medium_clamp | 18/30 = 60.0 % | [42.3, 75.4] |
| tool | 051_large_clamp | 48/76 = 63.2 % | [51.9, 73.1] |
| tool | 055_baseball | 57/73 = 78.1 % | [67.3, 86.0] |
| tool | 056_tennis_ball | 15/26 = 57.7 % | [38.9, 74.5] |
| tool | 065-a_cups | 18/22 = 81.8 % | [61.5, 92.7] |
| tool | 072-b_toy_airplane | 41/73 = 56.2 % | [44.8, 67.0] |
| cell.fixtures | id | 165/262 = 63.0 % | [57.0, 68.6] |
| cell.fixtures | none | 163/253 = 64.4 % | [58.4, 70.1] |
| cell.fixtures | ood | 183/267 = 68.5 % | [62.7, 73.8] |
| cell.target | test | 253/388 = 65.2 % | [60.3, 69.8] |
| cell.target | train | 258/394 = 65.5 % | [60.7, 70.0] |
| cell.tool | test | 269/394 = 68.3 % | [63.5, 72.7] |
| cell.tool | train | 242/388 = 62.4 % | [57.5, 67.0] |


## 3. SMOKE36 (development set; paired against a2rk_ref and against each variant's parent)

| controller | success | 95 % CI | objects lost | status |
|---|---|---|---|---|
| a2rk_ref | 121/288 = 42.0 % | [36.5, 47.8] | 68 | final |
| ours36 | 133/288 = 46.2 % | [40.5, 52.0] | 39 | final |
| ours36_e0 | 53/108 = 49.1 % | [39.8, 58.4] | 20 | partial (108 of 288) |
| ours36_gr | 129/288 = 44.8 % | [39.2, 50.6] | 32 | final |
| ours36_legacyfilter | 53/114 = 46.5 % | [37.6, 55.6] | 8 | partial (114 of 288) |
| ours36_nostage | 63/150 = 42.0 % | [34.4, 50.0] | 14 | partial (150 of 288) |
| ours36_u | 99/214 = 46.3 % | [39.7, 52.9] | 26 | partial (214 of 288) |
| ours36_w32 | 127/288 = 44.1 % | [38.5, 49.9] | 37 | final |

Pending (no records): kpam36, ours36_e05, ours36_rand, pddm36


**Paired ours36 vs a2rk_ref (SMOKE36, 288 common trials):** ours36 133/288 = 46.2 % vs a2rk_ref 121/288 = 42.0 %; Δ +4.2 pp; discordant 22/10; exact McNemar p = 0.050.
Objects lost on the common trials: ours36 39, a2rk_ref 68.

| by | level | n | ours36 | a2rk_ref | Δ pp | discordant A/B | McNemar p |
|---|---|---|---|---|---|---|---|
| context | low | 144 | 66/144 = 45.8 % | 61/144 = 42.4 % | +3.5 | 11/6 | 0.332 |
| context | none | 144 | 67/144 = 46.5 % | 60/144 = 41.7 % | +4.9 | 11/4 | 0.118 |
| family/stratum | reorientation/face | 96 | 19/96 = 19.8 % | 14/96 = 14.6 % | +5.2 | 9/4 | 0.267 |
| family/stratum | reorientation/yaw | 48 | 47/48 = 97.9 % | 46/48 = 95.8 % | +2.1 | 2/1 | 1.000 |
| family/stratum | repose/face | 96 | 19/96 = 19.8 % | 13/96 = 13.5 % | +6.2 | 11/5 | 0.210 |
| family/stratum | reposition/None | 48 | 48/48 = 100.0 % | 48/48 = 100.0 % | +0.0 | 0/0 | 1.000 |


**Paired ours36 vs ours36_w32 (SMOKE36, parent, 288 common trials):** ours36 133/288 = 46.2 % vs ours36_w32 127/288 = 44.1 %; Δ +2.1 pp; discordant 18/12; exact McNemar p = 0.362.
Objects lost on the common trials: ours36 39, ours36_w32 37.

| by | level | n | ours36 | ours36_w32 | Δ pp | discordant A/B | McNemar p |
|---|---|---|---|---|---|---|---|
| context | low | 144 | 66/144 = 45.8 % | 61/144 = 42.4 % | +3.5 | 10/5 | 0.302 |
| context | none | 144 | 67/144 = 46.5 % | 66/144 = 45.8 % | +0.7 | 8/7 | 1.000 |
| family/stratum | reorientation/face | 96 | 19/96 = 19.8 % | 17/96 = 17.7 % | +2.1 | 6/4 | 0.754 |
| family/stratum | reorientation/yaw | 48 | 47/48 = 97.9 % | 46/48 = 95.8 % | +2.1 | 2/1 | 1.000 |
| family/stratum | repose/face | 96 | 19/96 = 19.8 % | 16/96 = 16.7 % | +3.1 | 10/7 | 0.629 |
| family/stratum | reposition/None | 48 | 48/48 = 100.0 % | 48/48 = 100.0 % | +0.0 | 0/0 | 1.000 |


**Paired ours36_e0 vs a2rk_ref (SMOKE36, 108 common trials):** ours36_e0 53/108 = 49.1 % vs a2rk_ref 53/108 = 49.1 %; Δ +0.0 pp; discordant 5/5; exact McNemar p = 1.000.
Objects lost on the common trials: ours36_e0 20, a2rk_ref 21.

| by | level | n | ours36_e0 | a2rk_ref | Δ pp | discordant A/B | McNemar p |
|---|---|---|---|---|---|---|---|
| context | low | 53 | 29/53 = 54.7 % | 29/53 = 54.7 % | +0.0 | 2/2 | 1.000 |
| context | none | 55 | 24/55 = 43.6 % | 24/55 = 43.6 % | +0.0 | 3/3 | 1.000 |
| family/stratum | reorientation/face | 27 | 7/27 = 25.9 % | 7/27 = 25.9 % | +0.0 | 1/1 | 1.000 |
| family/stratum | reorientation/yaw | 17 | 15/17 = 88.2 % | 17/17 = 100.0 % | -11.8 | 0/2 | 0.500 |
| family/stratum | repose/face | 40 | 7/40 = 17.5 % | 5/40 = 12.5 % | +5.0 | 4/2 | 0.688 |
| family/stratum | reposition/None | 24 | 24/24 = 100.0 % | 24/24 = 100.0 % | +0.0 | 0/0 | 1.000 |


**Paired ours36_e0 vs ours36_w32 (SMOKE36, parent, 108 common trials):** ours36_e0 53/108 = 49.1 % vs ours36_w32 56/108 = 51.9 %; Δ -2.8 pp; discordant 0/3; exact McNemar p = 0.250.
Objects lost on the common trials: ours36_e0 20, ours36_w32 11.

| by | level | n | ours36_e0 | ours36_w32 | Δ pp | discordant A/B | McNemar p |
|---|---|---|---|---|---|---|---|
| context | low | 53 | 29/53 = 54.7 % | 29/53 = 54.7 % | +0.0 | 0/0 | 1.000 |
| context | none | 55 | 24/55 = 43.6 % | 27/55 = 49.1 % | -5.5 | 0/3 | 0.250 |
| family/stratum | reorientation/face | 27 | 7/27 = 25.9 % | 7/27 = 25.9 % | +0.0 | 0/0 | 1.000 |
| family/stratum | reorientation/yaw | 17 | 15/17 = 88.2 % | 17/17 = 100.0 % | -11.8 | 0/2 | 0.500 |
| family/stratum | repose/face | 40 | 7/40 = 17.5 % | 8/40 = 20.0 % | -2.5 | 0/1 | 1.000 |
| family/stratum | reposition/None | 24 | 24/24 = 100.0 % | 24/24 = 100.0 % | +0.0 | 0/0 | 1.000 |


**Paired ours36_gr vs a2rk_ref (SMOKE36, 288 common trials):** ours36_gr 129/288 = 44.8 % vs a2rk_ref 121/288 = 42.0 %; Δ +2.8 pp; discordant 17/9; exact McNemar p = 0.169.
Objects lost on the common trials: ours36_gr 32, a2rk_ref 68.

| by | level | n | ours36_gr | a2rk_ref | Δ pp | discordant A/B | McNemar p |
|---|---|---|---|---|---|---|---|
| context | low | 144 | 65/144 = 45.1 % | 61/144 = 42.4 % | +2.8 | 8/4 | 0.388 |
| context | none | 144 | 64/144 = 44.4 % | 60/144 = 41.7 % | +2.8 | 9/5 | 0.424 |
| family/stratum | reorientation/face | 96 | 11/96 = 11.5 % | 14/96 = 14.6 % | -3.1 | 2/5 | 0.453 |
| family/stratum | reorientation/yaw | 48 | 47/48 = 97.9 % | 46/48 = 95.8 % | +2.1 | 2/1 | 1.000 |
| family/stratum | repose/face | 96 | 23/96 = 24.0 % | 13/96 = 13.5 % | +10.4 | 13/3 | 0.021 |
| family/stratum | reposition/None | 48 | 48/48 = 100.0 % | 48/48 = 100.0 % | +0.0 | 0/0 | 1.000 |


**Paired ours36_legacyfilter vs a2rk_ref (SMOKE36, 114 common trials):** ours36_legacyfilter 53/114 = 46.5 % vs a2rk_ref 54/114 = 47.4 %; Δ -0.9 pp; discordant 0/1; exact McNemar p = 1.000.
Objects lost on the common trials: ours36_legacyfilter 8, a2rk_ref 23.

| by | level | n | ours36_legacyfilter | a2rk_ref | Δ pp | discordant A/B | McNemar p |
|---|---|---|---|---|---|---|---|
| context | low | 56 | 28/56 = 50.0 % | 29/56 = 51.8 % | -1.8 | 0/1 | 1.000 |
| context | none | 58 | 25/58 = 43.1 % | 25/58 = 43.1 % | +0.0 | 0/0 | 1.000 |
| family/stratum | reorientation/face | 31 | 6/31 = 19.4 % | 7/31 = 22.6 % | -3.2 | 0/1 | 1.000 |
| family/stratum | reorientation/yaw | 17 | 17/17 = 100.0 % | 17/17 = 100.0 % | +0.0 | 0/0 | 1.000 |
| family/stratum | repose/face | 41 | 5/41 = 12.2 % | 5/41 = 12.2 % | +0.0 | 0/0 | 1.000 |
| family/stratum | reposition/None | 25 | 25/25 = 100.0 % | 25/25 = 100.0 % | +0.0 | 0/0 | 1.000 |


**Paired ours36_legacyfilter vs ours36_w32 (SMOKE36, parent, 114 common trials):** ours36_legacyfilter 53/114 = 46.5 % vs ours36_w32 58/114 = 50.9 %; Δ -4.4 pp; discordant 2/7; exact McNemar p = 0.180.
Objects lost on the common trials: ours36_legacyfilter 8, ours36_w32 12.

| by | level | n | ours36_legacyfilter | ours36_w32 | Δ pp | discordant A/B | McNemar p |
|---|---|---|---|---|---|---|---|
| context | low | 56 | 28/56 = 50.0 % | 29/56 = 51.8 % | -1.8 | 1/2 | 1.000 |
| context | none | 58 | 25/58 = 43.1 % | 29/58 = 50.0 % | -6.9 | 1/5 | 0.219 |
| family/stratum | reorientation/face | 31 | 6/31 = 19.4 % | 8/31 = 25.8 % | -6.5 | 0/2 | 0.500 |
| family/stratum | reorientation/yaw | 17 | 17/17 = 100.0 % | 17/17 = 100.0 % | +0.0 | 0/0 | 1.000 |
| family/stratum | repose/face | 41 | 5/41 = 12.2 % | 8/41 = 19.5 % | -7.3 | 2/5 | 0.453 |
| family/stratum | reposition/None | 25 | 25/25 = 100.0 % | 25/25 = 100.0 % | +0.0 | 0/0 | 1.000 |


**Paired ours36_nostage vs a2rk_ref (SMOKE36, 150 common trials):** ours36_nostage 63/150 = 42.0 % vs a2rk_ref 65/150 = 43.3 %; Δ -1.3 pp; discordant 5/7; exact McNemar p = 0.774.
Objects lost on the common trials: ours36_nostage 14, a2rk_ref 35.

| by | level | n | ours36_nostage | a2rk_ref | Δ pp | discordant A/B | McNemar p |
|---|---|---|---|---|---|---|---|
| context | low | 79 | 33/79 = 41.8 % | 37/79 = 46.8 % | -5.1 | 2/6 | 0.289 |
| context | none | 71 | 30/71 = 42.3 % | 28/71 = 39.4 % | +2.8 | 3/1 | 0.625 |
| family/stratum | reorientation/face | 44 | 8/44 = 18.2 % | 7/44 = 15.9 % | +2.3 | 2/1 | 1.000 |
| family/stratum | reorientation/yaw | 23 | 22/23 = 95.7 % | 22/23 = 95.7 % | +0.0 | 0/0 | 1.000 |
| family/stratum | repose/face | 53 | 3/53 = 5.7 % | 6/53 = 11.3 % | -5.7 | 3/6 | 0.508 |
| family/stratum | reposition/None | 30 | 30/30 = 100.0 % | 30/30 = 100.0 % | +0.0 | 0/0 | 1.000 |


**Paired ours36_nostage vs ours36_w32 (SMOKE36, parent, 150 common trials):** ours36_nostage 63/150 = 42.0 % vs ours36_w32 70/150 = 46.7 %; Δ -4.7 pp; discordant 2/9; exact McNemar p = 0.065.
Objects lost on the common trials: ours36_nostage 14, ours36_w32 17.

| by | level | n | ours36_nostage | ours36_w32 | Δ pp | discordant A/B | McNemar p |
|---|---|---|---|---|---|---|---|
| context | low | 79 | 33/79 = 41.8 % | 38/79 = 48.1 % | -6.3 | 1/6 | 0.125 |
| context | none | 71 | 30/71 = 42.3 % | 32/71 = 45.1 % | -2.8 | 1/3 | 0.625 |
| family/stratum | reorientation/face | 44 | 8/44 = 18.2 % | 8/44 = 18.2 % | +0.0 | 0/0 | 1.000 |
| family/stratum | reorientation/yaw | 23 | 22/23 = 95.7 % | 22/23 = 95.7 % | +0.0 | 0/0 | 1.000 |
| family/stratum | repose/face | 53 | 3/53 = 5.7 % | 10/53 = 18.9 % | -13.2 | 2/9 | 0.065 |
| family/stratum | reposition/None | 30 | 30/30 = 100.0 % | 30/30 = 100.0 % | +0.0 | 0/0 | 1.000 |


**Paired ours36_u vs a2rk_ref (SMOKE36, 214 common trials):** ours36_u 99/214 = 46.3 % vs a2rk_ref 91/214 = 42.5 %; Δ +3.7 pp; discordant 18/10; exact McNemar p = 0.185.
Objects lost on the common trials: ours36_u 26, a2rk_ref 48.

| by | level | n | ours36_u | a2rk_ref | Δ pp | discordant A/B | McNemar p |
|---|---|---|---|---|---|---|---|
| context | low | 117 | 59/117 = 50.4 % | 51/117 = 43.6 % | +6.8 | 12/4 | 0.077 |
| context | none | 97 | 40/97 = 41.2 % | 40/97 = 41.2 % | +0.0 | 6/6 | 1.000 |
| family/stratum | reorientation/face | 68 | 8/68 = 11.8 % | 10/68 = 14.7 % | -2.9 | 3/5 | 0.727 |
| family/stratum | reorientation/yaw | 36 | 34/36 = 94.4 % | 35/36 = 97.2 % | -2.8 | 1/2 | 1.000 |
| family/stratum | repose/face | 74 | 21/74 = 28.4 % | 10/74 = 13.5 % | +14.9 | 14/3 | 0.013 |
| family/stratum | reposition/None | 36 | 36/36 = 100.0 % | 36/36 = 100.0 % | +0.0 | 0/0 | 1.000 |


**Paired ours36_u vs ours36 (SMOKE36, parent, 214 common trials):** ours36_u 99/214 = 46.3 % vs ours36 99/214 = 46.3 %; Δ +0.0 pp; discordant 14/14; exact McNemar p = 1.000.
Objects lost on the common trials: ours36_u 26, ours36 31.

| by | level | n | ours36_u | ours36 | Δ pp | discordant A/B | McNemar p |
|---|---|---|---|---|---|---|---|
| context | low | 117 | 59/117 = 50.4 % | 55/117 = 47.0 % | +3.4 | 11/7 | 0.481 |
| context | none | 97 | 40/97 = 41.2 % | 44/97 = 45.4 % | -4.1 | 3/7 | 0.344 |
| family/stratum | reorientation/face | 68 | 8/68 = 11.8 % | 13/68 = 19.1 % | -7.4 | 2/7 | 0.180 |
| family/stratum | reorientation/yaw | 36 | 34/36 = 94.4 % | 35/36 = 97.2 % | -2.8 | 1/2 | 1.000 |
| family/stratum | repose/face | 74 | 21/74 = 28.4 % | 15/74 = 20.3 % | +8.1 | 11/5 | 0.210 |
| family/stratum | reposition/None | 36 | 36/36 = 100.0 % | 36/36 = 100.0 % | +0.0 | 0/0 | 1.000 |


**Paired ours36_w32 vs a2rk_ref (SMOKE36, 288 common trials):** ours36_w32 127/288 = 44.1 % vs a2rk_ref 121/288 = 42.0 %; Δ +2.1 pp; discordant 14/8; exact McNemar p = 0.286.
Objects lost on the common trials: ours36_w32 37, a2rk_ref 68.

| by | level | n | ours36_w32 | a2rk_ref | Δ pp | discordant A/B | McNemar p |
|---|---|---|---|---|---|---|---|
| context | low | 144 | 61/144 = 42.4 % | 61/144 = 42.4 % | +0.0 | 5/5 | 1.000 |
| context | none | 144 | 66/144 = 45.8 % | 60/144 = 41.7 % | +4.2 | 9/3 | 0.146 |
| family/stratum | reorientation/face | 96 | 17/96 = 17.7 % | 14/96 = 14.6 % | +3.1 | 6/3 | 0.508 |
| family/stratum | reorientation/yaw | 48 | 46/48 = 95.8 % | 46/48 = 95.8 % | +0.0 | 0/0 | 1.000 |
| family/stratum | repose/face | 96 | 16/96 = 16.7 % | 13/96 = 13.5 % | +3.1 | 8/5 | 0.581 |
| family/stratum | reposition/None | 48 | 48/48 = 100.0 % | 48/48 = 100.0 % | +0.0 | 0/0 | 1.000 |


## 4. MPC36 filter counters (sums over records whose planner reports f_* counters)

| set | controller | records | proposed | prescore rej. | workspace rej. | sweep rej. | kin rej./seen | kept | fallback ws/sweep/kin | f_empty per trial | mean f_ms per call | edge hits |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| core | ours36 | 782 | 908903 | 0.6 % | 7.7 % | 0.1 % | 49134/166656 | 117522 | 0/0/0 | 8.96 | 309 | 32240 |
| core | ours36_gr | 252 | 342855 | 0.7 % | 8.3 % | 0.1 % | 28818/68491 | 39673 | 0/0/0 | 8.71 | 259 | 10614 |
| smoke | ours36 | 287 | 356062 | 0.8 % | 9.4 % | 0.0 % | 15877/79602 | 63725 | 0/0/0 | 1.06 | 588 | 19093 |
| smoke | ours36_e0 | 107 | 127185 | 0.8 % | 5.9 % | 0.0 % | 9317/30585 | 21268 | 0/0/0 | 1.22 | 665 | 0 |
| smoke | ours36_gr | 287 | 347529 | 0.8 % | 8.5 % | 0.0 % | 17056/80407 | 63351 | 0/0/0 | 1.62 | 425 | 17428 |
| smoke | ours36_legacyfilter | 113 | 129808 | 0.0 % | 0.0 % | 0.1 % | 9003/33259 | 24608 | 0/0/18 | 0.01 | 843 | 7190 |
| smoke | ours36_nostage | 149 | 200449 | 0.8 % | 6.1 % | 0.0 % | 9994/43191 | 33197 | 0/0/0 | 0.99 | 622 | 5180 |
| smoke | ours36_u | 213 | 263238 | 0.8 % | 7.3 % | 0.0 % | 11617/59465 | 47848 | 0/0/0 | 1.12 | 606 | 13325 |
| smoke | ours36_w32 | 287 | 364725 | 0.8 % | 6.5 % | 0.1 % | 21706/86546 | 64840 | 0/0/0 | 0.66 | 638 | 16171 |
| cross_dev | ours36 | 280 | 392845 | 0.7 % | 13.4 % | 0.1 % | 26386/78170 | 51784 | 0/0/0 | 19.10 | 221 | 14751 |
| cross_test | ours36 | 249 | 373056 | 0.6 % | 6.6 % | 0.2 % | 25685/73453 | 47768 | 0/0/0 | 7.58 | 410 | 9835 |
| factorial | ours36 | 216 | 337476 | 0.6 % | 7.8 % | 0.0 % | 14279/51927 | 37648 | 0/0/0 | 4.78 | 362 | 7889 |


## 5. FACTORIAL36: effector (tool / bare) x fixture (low fixture / none), paired by base trial

**ours36** (complete 2x2 quartets: 52 of 288 base trials):

| condition | success (all records) | success (complete quartets) | mean fixture-contact ticks (quartets) | status |
|---|---|---|---|---|
| tool_fix | 145/223 = 65.0 % | 33/52 = 63.5 % | 23.4 | partial (223 of 288) |
| tool_none | 43/72 = 59.7 % | 33/52 = 63.5 % | 0.0 | partial (72 of 288) |
| bare_fix | 49/72 = 68.1 % | 37/52 = 71.2 % | 23.8 | partial (72 of 288) |
| bare_none | 50/72 = 69.4 % | 38/52 = 73.1 % | 0.0 | partial (72 of 288) |


Fixture effect (tool) = +0.0 pp; fixture effect (bare) = -1.9 pp; difference of differences = +1.9 pp, task-group bootstrap 95 % CI [-7.7, +11.5] (1000 resamples over base ids). tool: fixture-assisted wins 3, fixture-induced losses 3, McNemar p = 1.000; bare: fixture-assisted wins 0, fixture-induced losses 1, McNemar p = 1.000.

## 6a. CROSS_TEST36 panels (task group x configuration under the frozen inner controller)

**ours36** (partial (250 of 500); 32 of 64 groups touched, 32 complete; uninformative complete groups (all success or all failure): 18 of 32; overall success 144/250 = 57.6 %):

| group | target | family | configs run | successes | note |
|---|---|---|---|---|---|
| x36t_000 | 008_pudding_box | reorientation | 8/8 | 4 |  |
| x36t_001 | 036_wood_block | repose | 8/8 | 0 | all failure |
| x36t_002 | 061_foam_brick | reposition | 7/7 | 7 | all success |
| x36t_003 | 071_nine_hole_peg_test | reorientation | 8/8 | 0 | all failure |
| x36t_004 | 073-a_lego_duplo | repose | 8/8 | 6 |  |
| x36t_005 | 073-e_lego_duplo | reorientation | 8/8 | 8 | all success |
| x36t_006 | COAST_GUARD_BOAT | repose | 8/8 | 6 |  |
| x36t_007 | Wrigley_Orbit_Mint_Varie | reposition | 8/8 | 5 |  |
| x36t_008 | Lego_Friends_Mia | reorientation | 8/8 | 8 | all success |
| x36t_009 | Thomas_Friends_Woodan_Ra | repose | 7/7 | 6 |  |
| x36t_010 | Ecoforms_Plant_Container | reorientation | 8/8 | 8 | all success |
| x36t_011 | Schleich_African_Black_R | repose | 8/8 | 0 | all failure |
| x36t_012 | Office_Depot_Dell_Series | reposition | 8/8 | 8 | all success |
| x36t_013 | 3D_Dollhouse_Swing | reorientation | 7/7 | 0 | all failure |
| x36t_014 | Guardians_of_the_Galaxy_ | repose | 7/7 | 1 |  |
| x36t_015 | BlackBlack_Nintendo_3DSX | reorientation | 8/8 | 0 | all failure |
| x36t_016 | Great_Dinos_Triceratops_ | repose | 8/8 | 4 |  |
| x36t_017 | Office_Depot_HP_74XL75_R | reposition | 8/8 | 6 |  |
| x36t_018 | 003_cracker_box | reorientation | 8/8 | 8 | all success |
| x36t_019 | Circo_Fish_Toothbrush_Ho | repose | 8/8 | 1 |  |
| x36t_020 | Perricone_MD_Cold_Plasma | reorientation | 8/8 | 8 | all success |
| x36t_021 | Crayola_Crayons_Washable | repose | 8/8 | 4 |  |
| x36t_022 | Markings_Letter_Holder | reposition | 8/8 | 8 | all success |
| x36t_023 | Vtech_Roll_Learn_Turtle | reorientation | 8/8 | 6 |  |
| x36t_024 | Granimals_20_Wooden_ABC_ | repose | 8/8 | 8 | all success |
| x36t_025 | BUNNY_RATTLE | reorientation | 8/8 | 0 | all failure |
| x36t_026 | SCHOOL_BUS | repose | 7/7 | 3 |  |
| x36t_027 | Whey_Protein_Chocolate_1 | reposition | 7/7 | 7 | all success |
| x36t_028 | 3D_Dollhouse_Sink | reorientation | 8/8 | 5 |  |
| x36t_029 | Perricone_MD_No_Bronzer_ | repose | 8/8 | 1 |  |
| x36t_030 | Tune_Belt_Sport_Armband_ | reorientation | 8/8 | 8 | all success |
| x36t_031 | Teenage_Mutant_Ninja_Tur | repose | 8/8 | 0 | all failure |


Per configuration (grasp id):

| configuration | success |
|---|---|
| 005_tomato_soup_can:g0 | 1/2 = 50.0 % |
| 005_tomato_soup_can:g1 | 1/2 = 50.0 % |
| 006_mustard_bottle:g0 | 0/4 = 0.0 % |
| 006_mustard_bottle:g1 | 0/4 = 0.0 % |
| 007_tuna_fish_can:g0 | 2/2 = 100.0 % |
| 007_tuna_fish_can:g1 | 1/1 = 100.0 % |
| 007_tuna_fish_can:g3 | 1/1 = 100.0 % |
| 009_gelatin_box:g0 | 0/1 = 0.0 % |
| 009_gelatin_box:g1 | 0/2 = 0.0 % |
| 009_gelatin_box:g2 | 0/1 = 0.0 % |
| 009_gelatin_box:g3 | 2/2 = 100.0 % |
| 010_potted_meat_can:g0 | 2/3 = 66.7 % |
| 010_potted_meat_can:g1 | 2/2 = 100.0 % |
| 010_potted_meat_can:g2 | 2/3 = 66.7 % |
| 011_banana:g0 | 0/1 = 0.0 % |
| 011_banana:g1 | 0/1 = 0.0 % |
| 011_banana:g3 | 1/2 = 50.0 % |
| 012_strawberry:g0 | 1/1 = 100.0 % |
| 012_strawberry:g1 | 1/1 = 100.0 % |
| 012_strawberry:g2 | 2/2 = 100.0 % |
| 012_strawberry:g3 | 2/2 = 100.0 % |
| 013_apple:g0 | 1/3 = 33.3 % |
| 013_apple:g1 | 0/3 = 0.0 % |
| 013_apple:g2 | 1/4 = 25.0 % |
| 014_lemon:g0 | 2/2 = 100.0 % |
| 014_lemon:g1 | 1/2 = 50.0 % |
| 014_lemon:g2 | 1/2 = 50.0 % |
| 014_lemon:g3 | 1/2 = 50.0 % |
| 015_peach:g0 | 1/1 = 100.0 % |
| 015_peach:g1 | 1/1 = 100.0 % |
| 015_peach:g3 | 2/2 = 100.0 % |
| 016_pear:g0 | 1/1 = 100.0 % |
| 016_pear:g1 | 2/2 = 100.0 % |
| 016_pear:g2 | 1/1 = 100.0 % |
| 016_pear:g3 | 2/2 = 100.0 % |
| 017_orange:g0 | 1/2 = 50.0 % |
| 017_orange:g1 | 3/4 = 75.0 % |
| 017_orange:g2 | 1/2 = 50.0 % |
| 017_orange:g3 | 2/2 = 100.0 % |
| 018_plum:g0 | 3/3 = 100.0 % |
| 018_plum:g1 | 3/4 = 75.0 % |
| 018_plum:g2 | 2/4 = 50.0 % |
| 018_plum:g3 | 3/3 = 100.0 % |
| 021_bleach_cleanser:g0 | 1/2 = 50.0 % |
| 021_bleach_cleanser:g1 | 1/2 = 50.0 % |
| 022_windex_bottle:g0 | 1/5 = 20.0 % |
| 022_windex_bottle:g1 | 1/5 = 20.0 % |
| 024_bowl:g0 | 1/3 = 33.3 % |
| 024_bowl:g1 | 2/3 = 66.7 % |
| 024_bowl:g2 | 1/2 = 50.0 % |
| 024_bowl:g3 | 2/4 = 50.0 % |
| 025_mug:g0 | 1/2 = 50.0 % |
| 025_mug:g1 | 1/2 = 50.0 % |
| 025_mug:g2 | 1/2 = 50.0 % |
| 026_sponge:g0 | 0/1 = 0.0 % |
| 026_sponge:g1 | 1/3 = 33.3 % |
| 026_sponge:g2 | 2/3 = 66.7 % |
| 026_sponge:g3 | 0/1 = 0.0 % |
| 028_skillet_lid:g0 | 3/6 = 50.0 % |
| 029_plate:g0 | 1/2 = 50.0 % |
| 029_plate:g1 | 2/3 = 66.7 % |
| 029_plate:g2 | 1/1 = 100.0 % |
| 030_fork:g0 | 1/1 = 100.0 % |
| 030_fork:g1 | 1/2 = 50.0 % |
| 030_fork:g2 | 0/1 = 0.0 % |
| 030_fork:g3 | 2/2 = 100.0 % |
| 031_spoon:g0 | 0/1 = 0.0 % |
| 031_spoon:g1 | 2/2 = 100.0 % |
| 031_spoon:g2 | 2/2 = 100.0 % |
| 031_spoon:g3 | 1/1 = 100.0 % |
| 032_knife:g0 | 1/1 = 100.0 % |
| 032_knife:g1 | 2/2 = 100.0 % |
| 032_knife:g2 | 1/1 = 100.0 % |
| 035_power_drill:g0 | 1/1 = 100.0 % |
| 035_power_drill:g1 | 2/2 = 100.0 % |
| 035_power_drill:g2 | 1/2 = 50.0 % |
| 035_power_drill:g3 | 0/1 = 0.0 % |
| 037_scissors:g0 | 1/1 = 100.0 % |
| 037_scissors:g1 | 1/1 = 100.0 % |
| 038_padlock:g0 | 1/3 = 33.3 % |
| 038_padlock:g1 | 1/2 = 50.0 % |
| 038_padlock:g2 | 1/2 = 50.0 % |
| 038_padlock:g3 | 1/1 = 100.0 % |
| 040_large_marker:g1 | 1/1 = 100.0 % |
| 040_large_marker:g2 | 1/1 = 100.0 % |
| 042_adjustable_wrench:g0 | 0/1 = 0.0 % |
| 042_adjustable_wrench:g1 | 1/1 = 100.0 % |
| 042_adjustable_wrench:g2 | 0/1 = 0.0 % |
| 042_adjustable_wrench:g3 | 1/1 = 100.0 % |
| 043_phillips_screwdriver:g0 | 0/2 = 0.0 % |
| 043_phillips_screwdriver:g1 | 2/2 = 100.0 % |
| 043_phillips_screwdriver:g2 | 1/2 = 50.0 % |
| 044_flat_screwdriver:g0 | 1/2 = 50.0 % |
| 044_flat_screwdriver:g1 | 1/1 = 100.0 % |
| 044_flat_screwdriver:g3 | 0/1 = 0.0 % |
| 048_hammer:g0 | 0/1 = 0.0 % |
| 048_hammer:g1 | 1/2 = 50.0 % |
| 048_hammer:g2 | 1/1 = 100.0 % |
| 050_medium_clamp:g1 | 0/1 = 0.0 % |
| 050_medium_clamp:g2 | 2/3 = 66.7 % |
| 050_medium_clamp:g3 | 2/2 = 100.0 % |
| 052_extra_large_clamp:g0 | 1/1 = 100.0 % |
| 052_extra_large_clamp:g1 | 0/2 = 0.0 % |
| 052_extra_large_clamp:g2 | 1/1 = 100.0 % |
| 052_extra_large_clamp:g3 | 3/4 = 75.0 % |
| 054_softball:g0 | 2/3 = 66.7 % |
| 054_softball:g1 | 2/2 = 100.0 % |
| 054_softball:g2 | 0/1 = 0.0 % |
| 055_baseball:g1 | 1/1 = 100.0 % |
| 055_baseball:g2 | 1/1 = 100.0 % |
| 056_tennis_ball:g1 | 1/1 = 100.0 % |
| 056_tennis_ball:g2 | 1/1 = 100.0 % |
| 057_racquetball:g0 | 1/1 = 100.0 % |
| 057_racquetball:g2 | 1/1 = 100.0 % |
| 058_golf_ball:g0 | 0/1 = 0.0 % |
| 058_golf_ball:g1 | 0/1 = 0.0 % |
| 065-a_cups:g0 | 0/1 = 0.0 % |
| 065-a_cups:g1 | 1/2 = 50.0 % |
| 065-a_cups:g2 | 2/2 = 100.0 % |
| 065-a_cups:g3 | 1/3 = 33.3 % |
| 065-b_cups:g0 | 0/1 = 0.0 % |
| 065-b_cups:g2 | 0/1 = 0.0 % |
| 065-c_cups:g0 | 1/2 = 50.0 % |
| 065-c_cups:g1 | 0/1 = 0.0 % |
| 065-c_cups:g3 | 2/3 = 66.7 % |
| 072-b_toy_airplane:g0 | 0/2 = 0.0 % |
| 072-b_toy_airplane:g1 | 0/2 = 0.0 % |
| 072-c_toy_airplane:g0 | 1/1 = 100.0 % |
| 072-c_toy_airplane:g2 | 0/1 = 0.0 % |
| 073-b_lego_duplo:g0 | 2/2 = 100.0 % |
| 073-b_lego_duplo:g2 | 1/1 = 100.0 % |
| 073-b_lego_duplo:g3 | 1/1 = 100.0 % |

Per tool and per grasp family:

| tool | success |
|---|---|
| 005_tomato_soup_can | 2/4 = 50.0 % |
| 006_mustard_bottle | 0/8 = 0.0 % |
| 007_tuna_fish_can | 4/4 = 100.0 % |
| 009_gelatin_box | 2/6 = 33.3 % |
| 010_potted_meat_can | 6/8 = 75.0 % |
| 011_banana | 1/4 = 25.0 % |
| 012_strawberry | 6/6 = 100.0 % |
| 013_apple | 2/10 = 20.0 % |
| 014_lemon | 5/8 = 62.5 % |
| 015_peach | 4/4 = 100.0 % |
| 016_pear | 6/6 = 100.0 % |
| 017_orange | 7/10 = 70.0 % |
| 018_plum | 11/14 = 78.6 % |
| 021_bleach_cleanser | 2/4 = 50.0 % |
| 022_windex_bottle | 2/10 = 20.0 % |
| 024_bowl | 6/12 = 50.0 % |
| 025_mug | 3/6 = 50.0 % |
| 026_sponge | 3/8 = 37.5 % |
| 028_skillet_lid | 3/6 = 50.0 % |
| 029_plate | 4/6 = 66.7 % |
| 030_fork | 4/6 = 66.7 % |
| 031_spoon | 5/6 = 83.3 % |
| 032_knife | 4/4 = 100.0 % |
| 035_power_drill | 4/6 = 66.7 % |
| 037_scissors | 2/2 = 100.0 % |
| 038_padlock | 4/8 = 50.0 % |
| 040_large_marker | 2/2 = 100.0 % |
| 042_adjustable_wrench | 2/4 = 50.0 % |
| 043_phillips_screwdriver | 3/6 = 50.0 % |
| 044_flat_screwdriver | 2/4 = 50.0 % |
| 048_hammer | 2/4 = 50.0 % |
| 050_medium_clamp | 4/6 = 66.7 % |
| 052_extra_large_clamp | 5/8 = 62.5 % |
| 054_softball | 4/6 = 66.7 % |
| 055_baseball | 2/2 = 100.0 % |
| 056_tennis_ball | 2/2 = 100.0 % |
| 057_racquetball | 2/2 = 100.0 % |
| 058_golf_ball | 0/2 = 0.0 % |
| 065-a_cups | 4/8 = 50.0 % |
| 065-b_cups | 0/2 = 0.0 % |
| 065-c_cups | 3/6 = 50.0 % |
| 072-b_toy_airplane | 0/4 = 0.0 % |
| 072-c_toy_airplane | 1/2 = 50.0 % |
| 073-b_lego_duplo | 4/4 = 100.0 % |

| grasp family | success |
|---|---|
| A-handle | 36/61 = 59.0 % |
| A-head | 20/35 = 57.1 % |
| T-handle | 32/65 = 49.2 % |
| T-head | 32/54 = 59.3 % |
| T-mid | 24/35 = 68.6 % |


## 6b. CROSS_DEV36 panels (task group x configuration under the frozen inner controller)

**ours36** (partial (281 of 999); 66 of 128 groups touched, 30 complete; uninformative complete groups (all success or all failure): 13 of 30; overall success 139/281 = 49.5 %):

| group | target | family | configs run | successes | note |
|---|---|---|---|---|---|
| x36d_000 | 008_pudding_box | reorientation | 8/8 | 1 |  |
| x36d_001 | 036_wood_block | repose | 8/8 | 0 | all failure |
| x36d_002 | 061_foam_brick | reposition | 8/8 | 7 |  |
| x36d_003 | 071_nine_hole_peg_test | reorientation | 8/8 | 1 |  |
| x36d_004 | 073-a_lego_duplo | repose | 8/8 | 7 |  |
| x36d_005 | 073-e_lego_duplo | reorientation | 7/7 | 4 |  |
| x36d_006 | COAST_GUARD_BOAT | repose | 8/8 | 6 |  |
| x36d_007 | Wrigley_Orbit_Mint_Varie | reposition | 8/8 | 8 | all success |
| x36d_008 | Lego_Friends_Mia | reorientation | 8/8 | 8 | all success |
| x36d_009 | Thomas_Friends_Woodan_Ra | repose | 8/8 | 0 | all failure |
| x36d_010 | Ecoforms_Plant_Container | reorientation | 7/7 | 7 | all success |
| x36d_011 | Schleich_African_Black_R | repose | 7/7 | 0 | all failure |
| x36d_012 | Office_Depot_Dell_Series | reposition | 7/7 | 4 |  |
| x36d_013 | 3D_Dollhouse_Swing | reorientation | 8/8 | 1 |  |
| x36d_014 | Guardians_of_the_Galaxy_ | repose | 8/8 | 5 |  |
| x36d_015 | BlackBlack_Nintendo_3DSX | reorientation | 8/8 | 0 | all failure |
| x36d_016 | Great_Dinos_Triceratops_ | repose | 8/8 | 4 |  |
| x36d_017 | Office_Depot_HP_74XL75_R | reposition | 7/7 | 7 | all success |
| x36d_018 | 003_cracker_box | reorientation | 8/8 | 4 |  |
| x36d_019 | Circo_Fish_Toothbrush_Ho | repose | 8/8 | 0 | all failure |
| x36d_020 | Perricone_MD_Cold_Plasma | reorientation | 8/8 | 4 |  |
| x36d_021 | 008_pudding_box | repose | 8/8 | 5 |  |
| x36d_022 | 036_wood_block | reposition | 8/8 | 8 | all success |
| x36d_023 | 061_foam_brick | reorientation | 8/8 | 3 |  |
| x36d_024 | 071_nine_hole_peg_test | repose | 8/8 | 3 |  |
| x36d_025 | 073-a_lego_duplo | reorientation | 7/7 | 5 |  |
| x36d_026 | 073-e_lego_duplo | repose | 7/7 | 6 |  |
| x36d_027 | COAST_GUARD_BOAT | reposition | 8/8 | 8 | all success |
| x36d_028 | Wrigley_Orbit_Mint_Varie | reorientation | 8/8 | 0 | all failure |
| x36d_029 | Lego_Friends_Mia | repose | 8/8 | 0 | all failure |
| x36d_030 | Thomas_Friends_Woodan_Ra | reorientation | 5/7 | 5 |  |
| x36d_032 | Schleich_African_Black_R | reposition | 2/8 | 2 |  |
| x36d_033 | Office_Depot_Dell_Series | reorientation | 1/8 | 0 |  |
| x36d_035 | Guardians_of_the_Galaxy_ | reorientation | 4/8 | 0 |  |
| x36d_038 | Office_Depot_HP_74XL75_R | reorientation | 2/8 | 2 |  |
| x36d_039 | 003_cracker_box | repose | 1/7 | 0 |  |
| x36d_042 | 008_pudding_box | reposition | 1/8 | 1 |  |
| x36d_043 | 036_wood_block | reorientation | 1/7 | 0 |  |
| x36d_049 | Wrigley_Orbit_Mint_Varie | repose | 3/7 | 0 |  |
| x36d_051 | Thomas_Friends_Woodan_Ra | repose | 1/8 | 0 |  |
| x36d_053 | Schleich_African_Black_R | reorientation | 1/8 | 0 |  |
| x36d_061 | Circo_Fish_Toothbrush_Ho | repose | 1/7 | 0 |  |
| x36d_065 | 061_foam_brick | reorientation | 1/8 | 0 |  |
| x36d_066 | 071_nine_hole_peg_test | repose | 1/8 | 1 |  |
| x36d_067 | 073-a_lego_duplo | reposition | 1/8 | 1 |  |
| x36d_068 | 073-e_lego_duplo | reorientation | 1/8 | 0 |  |
| x36d_070 | Wrigley_Orbit_Mint_Varie | reorientation | 1/7 | 0 |  |
| x36d_071 | Lego_Friends_Mia | repose | 1/8 | 0 |  |
| x36d_072 | Thomas_Friends_Woodan_Ra | reposition | 1/8 | 0 |  |
| x36d_075 | Office_Depot_Dell_Series | reorientation | 1/8 | 0 |  |
| x36d_077 | Guardians_of_the_Galaxy_ | reposition | 1/8 | 1 |  |
| x36d_080 | Office_Depot_HP_74XL75_R | reorientation | 1/8 | 1 |  |
| x36d_083 | Perricone_MD_Cold_Plasma | reorientation | 1/8 | 1 |  |
| x36d_088 | 073-a_lego_duplo | reorientation | 1/8 | 1 |  |
| x36d_089 | 073-e_lego_duplo | repose | 1/8 | 1 |  |
| x36d_092 | Lego_Friends_Mia | reposition | 2/7 | 2 |  |
| x36d_094 | Ecoforms_Plant_Container | repose | 1/8 | 0 |  |
| x36d_095 | Schleich_African_Black_R | reorientation | 1/8 | 0 |  |
| x36d_100 | Great_Dinos_Triceratops_ | reorientation | 1/7 | 1 |  |
| x36d_103 | Circo_Fish_Toothbrush_Ho | reorientation | 1/7 | 0 |  |
| x36d_112 | Wrigley_Orbit_Mint_Varie | reposition | 1/8 | 0 |  |
| x36d_114 | Thomas_Friends_Woodan_Ra | repose | 1/8 | 1 |  |
| x36d_115 | Ecoforms_Plant_Container | reorientation | 1/8 | 0 |  |
| x36d_116 | Schleich_African_Black_R | repose | 1/7 | 1 |  |
| x36d_119 | Guardians_of_the_Galaxy_ | repose | 1/8 | 0 |  |
| x36d_122 | Office_Depot_HP_74XL75_R | reposition | 1/8 | 1 |  |


Per configuration (grasp id):

| configuration | success |
|---|---|
| 004_sugar_box:g0 | 4/5 = 80.0 % |
| 005_tomato_soup_can:g0 | 0/1 = 0.0 % |
| 005_tomato_soup_can:g1 | 0/2 = 0.0 % |
| 006_mustard_bottle:g0 | 0/2 = 0.0 % |
| 006_mustard_bottle:g1 | 1/3 = 33.3 % |
| 007_tuna_fish_can:g0 | 1/2 = 50.0 % |
| 007_tuna_fish_can:g1 | 1/2 = 50.0 % |
| 007_tuna_fish_can:g3 | 0/2 = 0.0 % |
| 009_gelatin_box:g0 | 4/5 = 80.0 % |
| 009_gelatin_box:g1 | 0/1 = 0.0 % |
| 009_gelatin_box:g2 | 2/2 = 100.0 % |
| 009_gelatin_box:g3 | 2/2 = 100.0 % |
| 010_potted_meat_can:g0 | 1/3 = 33.3 % |
| 010_potted_meat_can:g1 | 2/2 = 100.0 % |
| 010_potted_meat_can:g2 | 2/6 = 33.3 % |
| 011_banana:g1 | 1/1 = 100.0 % |
| 011_banana:g2 | 0/2 = 0.0 % |
| 011_banana:g3 | 1/2 = 50.0 % |
| 012_strawberry:g1 | 1/2 = 50.0 % |
| 012_strawberry:g2 | 1/1 = 100.0 % |
| 013_apple:g1 | 0/1 = 0.0 % |
| 013_apple:g2 | 1/1 = 100.0 % |
| 014_lemon:g0 | 3/4 = 75.0 % |
| 014_lemon:g1 | 4/4 = 100.0 % |
| 014_lemon:g2 | 2/5 = 40.0 % |
| 014_lemon:g3 | 1/3 = 33.3 % |
| 015_peach:g0 | 1/2 = 50.0 % |
| 015_peach:g1 | 1/2 = 50.0 % |
| 015_peach:g2 | 1/1 = 100.0 % |
| 015_peach:g3 | 2/2 = 100.0 % |
| 016_pear:g1 | 0/1 = 0.0 % |
| 017_orange:g0 | 0/1 = 0.0 % |
| 017_orange:g2 | 1/2 = 50.0 % |
| 017_orange:g3 | 1/1 = 100.0 % |
| 018_plum:g0 | 0/1 = 0.0 % |
| 018_plum:g1 | 0/1 = 0.0 % |
| 022_windex_bottle:g0 | 2/4 = 50.0 % |
| 022_windex_bottle:g1 | 1/3 = 33.3 % |
| 024_bowl:g1 | 0/1 = 0.0 % |
| 025_mug:g0 | 1/3 = 33.3 % |
| 025_mug:g1 | 1/2 = 50.0 % |
| 025_mug:g2 | 3/3 = 100.0 % |
| 026_sponge:g0 | 3/4 = 75.0 % |
| 026_sponge:g1 | 2/3 = 66.7 % |
| 026_sponge:g2 | 2/3 = 66.7 % |
| 026_sponge:g3 | 1/2 = 50.0 % |
| 028_skillet_lid:g0 | 3/3 = 100.0 % |
| 029_plate:g0 | 0/3 = 0.0 % |
| 029_plate:g1 | 1/1 = 100.0 % |
| 029_plate:g2 | 1/4 = 25.0 % |
| 031_spoon:g2 | 1/1 = 100.0 % |
| 031_spoon:g3 | 1/1 = 100.0 % |
| 032_knife:g0 | 0/3 = 0.0 % |
| 032_knife:g1 | 0/3 = 0.0 % |
| 032_knife:g3 | 0/4 = 0.0 % |
| 033_spatula:g0 | 1/2 = 50.0 % |
| 033_spatula:g1 | 1/1 = 100.0 % |
| 033_spatula:g3 | 0/1 = 0.0 % |
| 035_power_drill:g1 | 1/1 = 100.0 % |
| 035_power_drill:g2 | 1/2 = 50.0 % |
| 035_power_drill:g3 | 0/1 = 0.0 % |
| 037_scissors:g0 | 1/1 = 100.0 % |
| 037_scissors:g2 | 2/3 = 66.7 % |
| 037_scissors:g3 | 2/3 = 66.7 % |
| 038_padlock:g1 | 1/2 = 50.0 % |
| 038_padlock:g3 | 0/1 = 0.0 % |
| 040_large_marker:g0 | 0/1 = 0.0 % |
| 040_large_marker:g1 | 1/1 = 100.0 % |
| 040_large_marker:g2 | 1/2 = 50.0 % |
| 042_adjustable_wrench:g0 | 1/1 = 100.0 % |
| 042_adjustable_wrench:g2 | 1/1 = 100.0 % |
| 042_adjustable_wrench:g3 | 1/1 = 100.0 % |
| 043_phillips_screwdriver:g0 | 1/2 = 50.0 % |
| 043_phillips_screwdriver:g1 | 2/3 = 66.7 % |
| 043_phillips_screwdriver:g2 | 1/1 = 100.0 % |
| 043_phillips_screwdriver:g3 | 1/1 = 100.0 % |
| 044_flat_screwdriver:g0 | 0/3 = 0.0 % |
| 044_flat_screwdriver:g1 | 0/2 = 0.0 % |
| 044_flat_screwdriver:g2 | 0/1 = 0.0 % |
| 048_hammer:g0 | 1/2 = 50.0 % |
| 048_hammer:g1 | 1/3 = 33.3 % |
| 048_hammer:g2 | 2/6 = 33.3 % |
| 048_hammer:g3 | 2/3 = 66.7 % |
| 050_medium_clamp:g0 | 2/2 = 100.0 % |
| 050_medium_clamp:g1 | 1/3 = 33.3 % |
| 050_medium_clamp:g2 | 1/1 = 100.0 % |
| 050_medium_clamp:g3 | 3/3 = 100.0 % |
| 051_large_clamp:g0 | 1/1 = 100.0 % |
| 051_large_clamp:g1 | 2/4 = 50.0 % |
| 051_large_clamp:g2 | 1/1 = 100.0 % |
| 051_large_clamp:g3 | 0/1 = 0.0 % |
| 052_extra_large_clamp:g2 | 0/2 = 0.0 % |
| 052_extra_large_clamp:g3 | 0/1 = 0.0 % |
| 054_softball:g0 | 0/2 = 0.0 % |
| 054_softball:g1 | 1/2 = 50.0 % |
| 054_softball:g2 | 0/3 = 0.0 % |
| 055_baseball:g0 | 1/3 = 33.3 % |
| 055_baseball:g1 | 1/1 = 100.0 % |
| 055_baseball:g2 | 2/3 = 66.7 % |
| 055_baseball:g3 | 0/4 = 0.0 % |
| 056_tennis_ball:g0 | 0/1 = 0.0 % |
| 056_tennis_ball:g1 | 0/1 = 0.0 % |
| 056_tennis_ball:g2 | 0/1 = 0.0 % |
| 057_racquetball:g0 | 1/1 = 100.0 % |
| 057_racquetball:g1 | 1/3 = 33.3 % |
| 057_racquetball:g2 | 4/4 = 100.0 % |
| 058_golf_ball:g0 | 2/2 = 100.0 % |
| 058_golf_ball:g1 | 1/2 = 50.0 % |
| 058_golf_ball:g2 | 1/3 = 33.3 % |
| 058_golf_ball:g3 | 1/4 = 25.0 % |
| 065-b_cups:g1 | 2/5 = 40.0 % |
| 065-b_cups:g2 | 2/3 = 66.7 % |
| 065-b_cups:g3 | 1/1 = 100.0 % |
| 065-c_cups:g0 | 2/3 = 66.7 % |
| 065-c_cups:g1 | 1/2 = 50.0 % |
| 065-c_cups:g2 | 0/1 = 0.0 % |
| 072-b_toy_airplane:g0 | 0/1 = 0.0 % |
| 072-b_toy_airplane:g1 | 1/1 = 100.0 % |
| 072-b_toy_airplane:g2 | 0/1 = 0.0 % |
| 072-b_toy_airplane:g3 | 1/1 = 100.0 % |
| 072-c_toy_airplane:g0 | 3/6 = 50.0 % |
| 072-c_toy_airplane:g1 | 0/1 = 0.0 % |
| 072-c_toy_airplane:g2 | 0/3 = 0.0 % |
| 072-c_toy_airplane:g3 | 3/4 = 75.0 % |
| 073-b_lego_duplo:g0 | 3/3 = 100.0 % |
| 073-b_lego_duplo:g1 | 0/1 = 0.0 % |
| 073-b_lego_duplo:g3 | 2/2 = 100.0 % |

Per tool and per grasp family:

| tool | success |
|---|---|
| 004_sugar_box | 4/5 = 80.0 % |
| 005_tomato_soup_can | 0/3 = 0.0 % |
| 006_mustard_bottle | 1/5 = 20.0 % |
| 007_tuna_fish_can | 2/6 = 33.3 % |
| 009_gelatin_box | 8/10 = 80.0 % |
| 010_potted_meat_can | 5/11 = 45.5 % |
| 011_banana | 2/5 = 40.0 % |
| 012_strawberry | 2/3 = 66.7 % |
| 013_apple | 1/2 = 50.0 % |
| 014_lemon | 10/16 = 62.5 % |
| 015_peach | 5/7 = 71.4 % |
| 016_pear | 0/1 = 0.0 % |
| 017_orange | 2/4 = 50.0 % |
| 018_plum | 0/2 = 0.0 % |
| 022_windex_bottle | 3/7 = 42.9 % |
| 024_bowl | 0/1 = 0.0 % |
| 025_mug | 5/8 = 62.5 % |
| 026_sponge | 8/12 = 66.7 % |
| 028_skillet_lid | 3/3 = 100.0 % |
| 029_plate | 2/8 = 25.0 % |
| 031_spoon | 2/2 = 100.0 % |
| 032_knife | 0/10 = 0.0 % |
| 033_spatula | 2/4 = 50.0 % |
| 035_power_drill | 2/4 = 50.0 % |
| 037_scissors | 5/7 = 71.4 % |
| 038_padlock | 1/3 = 33.3 % |
| 040_large_marker | 2/4 = 50.0 % |
| 042_adjustable_wrench | 3/3 = 100.0 % |
| 043_phillips_screwdriver | 5/7 = 71.4 % |
| 044_flat_screwdriver | 0/6 = 0.0 % |
| 048_hammer | 6/14 = 42.9 % |
| 050_medium_clamp | 7/9 = 77.8 % |
| 051_large_clamp | 4/7 = 57.1 % |
| 052_extra_large_clamp | 0/3 = 0.0 % |
| 054_softball | 1/7 = 14.3 % |
| 055_baseball | 4/11 = 36.4 % |
| 056_tennis_ball | 0/3 = 0.0 % |
| 057_racquetball | 6/8 = 75.0 % |
| 058_golf_ball | 5/11 = 45.5 % |
| 065-b_cups | 5/9 = 55.6 % |
| 065-c_cups | 3/6 = 50.0 % |
| 072-b_toy_airplane | 2/4 = 50.0 % |
| 072-c_toy_airplane | 6/14 = 42.9 % |
| 073-b_lego_duplo | 5/6 = 83.3 % |

| grasp family | success |
|---|---|
| A-handle | 29/71 = 40.8 % |
| A-head | 11/28 = 39.3 % |
| T-handle | 39/72 = 54.2 % |
| T-head | 32/57 = 56.1 % |
| T-mid | 28/53 = 52.8 % |


## 7. DEPLOY36: selector arms on the common denominator (tasks where every arm has a record)

pending (no deploy records)

## 8. CATALOG36: per tool success (every usable tool instance, grasps cycled)

pending (no catalog records)
