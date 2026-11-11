# Phase 3.6 results

Generated 2026-11-11 20:16 CET at commit `e243da48` by `scripts/v36/analyze36.py` from immutable records under `results/phase_3_6/eval/`. Counts with denominators; Wilson 95 % intervals; paired exact McNemar tests on common trials. Pending and partial work is marked; a partial controller is never reported as a full result. OURS = `ours36`; parents for the development ablations: ours36 -> ours36_w32, ours36_u -> ours36, ours36_e0 -> ours36_w32, ours36_e05 -> ours36_w32, ours36_nostage -> ours36_w32, ours36_legacyfilter -> ours36_w32, ours36_rand -> ours36_w32, pddm36 -> a2rk_ref, kpam36 -> a2rk_ref.

## Status

| set | controller | records | manifest | status |
|---|---|---|---|---|
| core | a2rk_ref | 642 | 1029 | partial (642 of 1029) |
| core | ours36 | 494 | 1029 | partial (494 of 1029) |
| smoke | a2rk_ref | 288 | 288 | final |
| smoke | ours36 | 288 | 288 | final |
| smoke | ours36_e0 | 108 | 288 | partial (108 of 288) |
| smoke | ours36_legacyfilter | 114 | 288 | partial (114 of 288) |
| smoke | ours36_nostage | 150 | 288 | partial (150 of 288) |
| smoke | ours36_u | 214 | 288 | partial (214 of 288) |
| smoke | ours36_w32 | 288 | 288 | final |
| cross_dev | ours36 | 281 | 999 | partial (281 of 999) |
| cross_test | ours36 | 55 | 500 | partial (55 of 500) |
| factorial | ours36 | 10 | 864 | partial (10 of 864) |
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
| a2rk_ref | 401/642 = 62.5 % | [58.7, 66.1] | 67 | 112 | 106 | 22 | 1 | 407 | 387 | partial (642 of 1029) |
| ours36 | 326/494 = 66.0 % | [61.7, 70.0] | 43 | 70 | 96 | 0 | 2 | 440 | 535 | partial (494 of 1029) |

Pending (no records): kpam36, ours36_e0, ours36_e05, ours36_legacyfilter, ours36_nostage, ours36_rand, ours36_u, ours36_w32, pddm36


**SMOKE36** (manifest 288 trials):

| controller | success | Wilson 95 % CI | invalid starts | objects lost | timeouts (failed, no reason) | workspace stops | unsafe force | mean plan_ms | pending | status |
|---|---|---|---|---|---|---|---|---|---|---|
| a2rk_ref | 121/288 = 42.0 % | [36.5, 47.8] | 38 | 68 | 75 | 22 | 1 | 407 | 0 | final |
| ours36 | 133/288 = 46.2 % | [40.5, 52.0] | 39 | 39 | 111 | 3 | 1 | 370 | 0 | final |
| ours36_e0 | 53/108 = 49.1 % | [39.8, 58.4] | 19 | 20 | 34 | 0 | 0 | 435 | 180 | partial (108 of 288) |
| ours36_legacyfilter | 53/114 = 46.5 % | [37.6, 55.6] | 20 | 8 | 44 | 6 | 2 | 411 | 174 | partial (114 of 288) |
| ours36_nostage | 63/150 = 42.0 % | [34.4, 50.0] | 24 | 14 | 67 | 3 | 2 | 384 | 138 | partial (150 of 288) |
| ours36_u | 99/214 = 46.3 % | [39.7, 52.9] | 33 | 26 | 84 | 1 | 3 | 373 | 74 | partial (214 of 288) |
| ours36_w32 | 127/288 = 44.1 % | [38.5, 49.9] | 39 | 37 | 120 | 3 | 0 | 394 | 0 | final |

Pending (no records): kpam36, ours36_e05, ours36_rand, pddm36


**CROSS_DEV36** (manifest 999 trials):

| controller | success | Wilson 95 % CI | invalid starts | objects lost | timeouts (failed, no reason) | workspace stops | unsafe force | mean plan_ms | pending | status |
|---|---|---|---|---|---|---|---|---|---|---|
| ours36 | 139/281 = 49.5 % | [43.7, 55.3] | 35 | 49 | 91 | 1 | 0 | 581 | 718 | partial (281 of 999) |

Pending (no records): a2rk_ref, kpam36, ours36_e0, ours36_e05, ours36_legacyfilter, ours36_nostage, ours36_rand, ours36_u, ours36_w32, pddm36


**CROSS_TEST36** (manifest 500 trials):

| controller | success | Wilson 95 % CI | invalid starts | objects lost | timeouts (failed, no reason) | workspace stops | unsafe force | mean plan_ms | pending | status |
|---|---|---|---|---|---|---|---|---|---|---|
| ours36 | 33/55 = 60.0 % | [46.8, 71.9] | 4 | 8 | 14 | 0 | 0 | 535 | 445 | partial (55 of 500) |

Pending (no records): a2rk_ref, kpam36, ours36_e0, ours36_e05, ours36_legacyfilter, ours36_nostage, ours36_rand, ours36_u, ours36_w32, pddm36


**DEPLOY36** (manifest 256 trials; deploy counts the records present per controller directory, see section 7 for the per-arm denominators):

pending (no records)

**CATALOG36** (manifest 206 trials):

pending (no records)

**FACTORIAL36** (manifest 864 trials; factorial ids are <base_id>__<cond> for the 3 derived conditions):

| controller | success | Wilson 95 % CI | invalid starts | objects lost | timeouts (failed, no reason) | workspace stops | unsafe force | mean plan_ms | pending | status |
|---|---|---|---|---|---|---|---|---|---|---|
| ours36 | 8/10 = 80.0 % | [49.0, 94.3] | 0 | 0 | 2 | 0 | 0 | 232 | 854 | partial (10 of 864) |

Pending (no records): a2rk_ref, kpam36, ours36_e0, ours36_e05, ours36_legacyfilter, ours36_nostage, ours36_rand, ours36_u, ours36_w32, pddm36


## 2. CORE36: paired comparisons against the reference (a2rk_ref) on common trials

**Paired ours36 vs a2rk_ref (CORE36, ours36 partial (494 of 1029), 494 common trials):** ours36 326/494 = 66.0 % vs a2rk_ref 310/494 = 62.8 %; Δ +3.2 pp; discordant 37/21; exact McNemar p = 0.048.

| by | level | n | ours36 | a2rk_ref | Δ pp | discordant A/B | McNemar p |
|---|---|---|---|---|---|---|---|
| family/stratum | reorientation/face | 81 | 22/81 = 27.2 % | 26/81 = 32.1 % | -4.9 | 2/6 | 0.289 |
| family/stratum | reorientation/yaw | 82 | 71/82 = 86.6 % | 68/82 = 82.9 % | +3.7 | 5/2 | 0.453 |
| family/stratum | repose/face | 75 | 20/75 = 26.7 % | 16/75 = 21.3 % | +5.3 | 5/1 | 0.219 |
| family/stratum | repose/yaw | 89 | 51/89 = 57.3 % | 46/89 = 51.7 % | +5.6 | 14/9 | 0.405 |
| family/stratum | reposition/None | 167 | 162/167 = 97.0 % | 154/167 = 92.2 % | +4.8 | 11/3 | 0.057 |
| constraint | low_block | 58 | 37/58 = 63.8 % | 36/58 = 62.1 % | +1.7 | 3/2 | 1.000 |
| constraint | low_rail | 25 | 16/25 = 64.0 % | 16/25 = 64.0 % | +0.0 | 0/0 | 1.000 |
| constraint | low_step | 116 | 80/116 = 69.0 % | 73/116 = 62.9 % | +6.0 | 13/6 | 0.167 |
| constraint | low_wall | 136 | 87/136 = 64.0 % | 84/136 = 61.8 % | +2.2 | 10/7 | 0.629 |
| constraint | none | 159 | 106/159 = 66.7 % | 101/159 = 63.5 % | +3.1 | 11/6 | 0.332 |
| height_mm | 0 | 159 | 106/159 = 66.7 % | 101/159 = 63.5 % | +3.1 | 11/6 | 0.332 |
| height_mm | 2 | 96 | 75/96 = 78.1 % | 71/96 = 74.0 % | +4.2 | 9/5 | 0.424 |
| height_mm | 5 | 83 | 39/83 = 47.0 % | 40/83 = 48.2 % | -1.2 | 3/4 | 1.000 |
| height_mm | 8 | 83 | 65/83 = 78.3 % | 57/83 = 68.7 % | +9.6 | 12/4 | 0.077 |
| height_mm | 10 | 73 | 41/73 = 56.2 % | 41/73 = 56.2 % | +0.0 | 2/2 | 1.000 |
| height/min-extent | 0.1-0.3 | 147 | 96/147 = 65.3 % | 89/147 = 60.5 % | +4.8 | 12/5 | 0.143 |
| height/min-extent | < 0.1 | 334 | 220/334 = 65.9 % | 211/334 = 63.2 % | +2.7 | 25/16 | 0.211 |
| height/min-extent | > 0.3 | 13 | 10/13 = 76.9 % | 10/13 = 76.9 % | +0.0 | 0/0 | 1.000 |
| target category | block | 73 | 49/73 = 67.1 % | 46/73 = 63.0 % | +4.1 | 6/3 | 0.508 |
| target category | bottle | 29 | 17/29 = 58.6 % | 16/29 = 55.2 % | +3.4 | 2/1 | 1.000 |
| target category | box | 154 | 99/154 = 64.3 % | 93/154 = 60.4 % | +3.9 | 12/6 | 0.238 |
| target category | container | 49 | 32/49 = 65.3 % | 28/49 = 57.1 % | +8.2 | 7/3 | 0.344 |
| target category | figure_toy | 124 | 82/124 = 66.1 % | 79/124 = 63.7 % | +2.4 | 6/3 | 0.508 |
| target category | vehicle_toy | 65 | 47/65 = 72.3 % | 48/65 = 73.8 % | -1.5 | 4/5 | 1.000 |
| tool | 004_sugar_box | 17 | 13/17 = 76.5 % | 12/17 = 70.6 % | +5.9 | 1/0 | 1.000 |
| tool | 005_tomato_soup_can | 12 | 4/12 = 33.3 % | 4/12 = 33.3 % | +0.0 | 0/0 | 1.000 |
| tool | 007_tuna_fish_can | 17 | 13/17 = 76.5 % | 13/17 = 76.5 % | +0.0 | 1/1 | 1.000 |
| tool | 011_banana | 19 | 10/19 = 52.6 % | 12/19 = 63.2 % | -10.5 | 0/2 | 0.500 |
| tool | 013_apple | 10 | 5/10 = 50.0 % | 6/10 = 60.0 % | -10.0 | 0/1 | 1.000 |
| tool | 026_sponge | 20 | 13/20 = 65.0 % | 12/20 = 60.0 % | +5.0 | 2/1 | 1.000 |
| tool | 030_fork | 17 | 14/17 = 82.4 % | 15/17 = 88.2 % | -5.9 | 0/1 | 1.000 |
| tool | 031_spoon | 13 | 9/13 = 69.2 % | 10/13 = 76.9 % | -7.7 | 0/1 | 1.000 |
| tool | 032_knife | 56 | 40/56 = 71.4 % | 37/56 = 66.1 % | +5.4 | 6/3 | 0.508 |
| tool | 037_scissors | 51 | 36/51 = 70.6 % | 36/51 = 70.6 % | +0.0 | 3/3 | 1.000 |
| tool | 040_large_marker | 17 | 11/17 = 64.7 % | 10/17 = 58.8 % | +5.9 | 2/1 | 1.000 |
| tool | 042_adjustable_wrench | 23 | 14/23 = 60.9 % | 13/23 = 56.5 % | +4.3 | 1/0 | 1.000 |
| tool | 043_phillips_screwdriver | 20 | 11/20 = 55.0 % | 11/20 = 55.0 % | +0.0 | 1/1 | 1.000 |
| tool | 044_flat_screwdriver | 10 | 9/10 = 90.0 % | 8/10 = 80.0 % | +10.0 | 1/0 | 1.000 |
| tool | 050_medium_clamp | 22 | 14/22 = 63.6 % | 14/22 = 63.6 % | +0.0 | 1/1 | 1.000 |
| tool | 051_large_clamp | 44 | 29/44 = 65.9 % | 26/44 = 59.1 % | +6.8 | 5/2 | 0.453 |
| tool | 055_baseball | 40 | 31/40 = 77.5 % | 25/40 = 62.5 % | +15.0 | 6/0 | 0.031 |
| tool | 056_tennis_ball | 16 | 10/16 = 62.5 % | 9/16 = 56.2 % | +6.2 | 1/0 | 1.000 |
| tool | 065-a_cups | 16 | 12/16 = 75.0 % | 12/16 = 75.0 % | +0.0 | 0/0 | 1.000 |
| tool | 072-b_toy_airplane | 54 | 28/54 = 51.9 % | 25/54 = 46.3 % | +5.6 | 6/3 | 0.508 |
| cell.fixtures | id | 168 | 107/168 = 63.7 % | 105/168 = 62.5 % | +1.2 | 12/10 | 0.832 |
| cell.fixtures | none | 159 | 106/159 = 66.7 % | 101/159 = 63.5 % | +3.1 | 11/6 | 0.332 |
| cell.fixtures | ood | 167 | 113/167 = 67.7 % | 104/167 = 62.3 % | +5.4 | 14/5 | 0.064 |
| cell.target | test | 245 | 159/245 = 64.9 % | 147/245 = 60.0 % | +4.9 | 20/8 | 0.036 |
| cell.target | train | 249 | 167/249 = 67.1 % | 163/249 = 65.5 % | +1.6 | 17/13 | 0.585 |
| cell.tool | test | 245 | 164/245 = 66.9 % | 149/245 = 60.8 % | +6.1 | 26/11 | 0.020 |
| cell.tool | train | 249 | 162/249 = 65.1 % | 161/249 = 64.7 % | +0.4 | 11/10 | 1.000 |


**a2rk_ref alone on CORE36 (partial (642 of 1029)):**

| by | level | a2rk_ref success | 95 % CI |
|---|---|---|---|
| family/stratum | reorientation/face | 30/106 = 28.3 % | [20.6, 37.5] |
| family/stratum | reorientation/yaw | 91/107 = 85.0 % | [77.1, 90.6] |
| family/stratum | repose/face | 21/101 = 20.8 % | [14.0, 29.7] |
| family/stratum | repose/yaw | 58/111 = 52.3 % | [43.0, 61.3] |
| family/stratum | reposition/None | 201/217 = 92.6 % | [88.4, 95.4] |
| constraint | low_block | 52/79 = 65.8 % | [54.8, 75.3] |
| constraint | low_rail | 20/32 = 62.5 % | [45.3, 77.1] |
| constraint | low_step | 93/151 = 61.6 % | [53.6, 69.0] |
| constraint | low_wall | 107/172 = 62.2 % | [54.8, 69.1] |
| constraint | none | 129/208 = 62.0 % | [55.3, 68.3] |
| height_mm | 0 | 129/208 = 62.0 % | [55.3, 68.3] |
| height_mm | 2 | 93/122 = 76.2 % | [67.9, 82.9] |
| height_mm | 5 | 53/113 = 46.9 % | [38.0, 56.1] |
| height_mm | 8 | 74/102 = 72.5 % | [63.2, 80.3] |
| height_mm | 10 | 52/97 = 53.6 % | [43.7, 63.2] |
| height/min-extent | 0.1-0.3 | 117/188 = 62.2 % | [55.1, 68.9] |
| height/min-extent | < 0.1 | 273/438 = 62.3 % | [57.7, 66.7] |
| height/min-extent | > 0.3 | 11/16 = 68.8 % | [44.4, 85.8] |
| target category | block | 65/100 = 65.0 % | [55.3, 73.6] |
| target category | bottle | 22/37 = 59.5 % | [43.5, 73.7] |
| target category | box | 115/189 = 60.8 % | [53.7, 67.5] |
| target category | container | 35/62 = 56.5 % | [44.1, 68.1] |
| target category | figure_toy | 99/163 = 60.7 % | [53.1, 67.9] |
| target category | vehicle_toy | 65/91 = 71.4 % | [61.4, 79.7] |
| tool | 004_sugar_box | 15/22 = 68.2 % | [47.3, 83.6] |
| tool | 005_tomato_soup_can | 7/18 = 38.9 % | [20.3, 61.4] |
| tool | 007_tuna_fish_can | 17/23 = 73.9 % | [53.5, 87.5] |
| tool | 011_banana | 15/24 = 62.5 % | [42.7, 78.8] |
| tool | 013_apple | 10/16 = 62.5 % | [38.6, 81.5] |
| tool | 026_sponge | 15/25 = 60.0 % | [40.7, 76.6] |
| tool | 030_fork | 17/22 = 77.3 % | [56.6, 89.9] |
| tool | 031_spoon | 12/17 = 70.6 % | [46.9, 86.7] |
| tool | 032_knife | 47/71 = 66.2 % | [54.6, 76.1] |
| tool | 037_scissors | 48/69 = 69.6 % | [57.9, 79.2] |
| tool | 040_large_marker | 12/21 = 57.1 % | [36.5, 75.5] |
| tool | 042_adjustable_wrench | 15/26 = 57.7 % | [38.9, 74.5] |
| tool | 043_phillips_screwdriver | 12/25 = 48.0 % | [30.0, 66.5] |
| tool | 044_flat_screwdriver | 11/14 = 78.6 % | [52.4, 92.4] |
| tool | 050_medium_clamp | 14/25 = 56.0 % | [37.1, 73.3] |
| tool | 051_large_clamp | 39/63 = 61.9 % | [49.6, 72.9] |
| tool | 055_baseball | 38/57 = 66.7 % | [53.7, 77.5] |
| tool | 056_tennis_ball | 11/21 = 52.4 % | [32.4, 71.7] |
| tool | 065-a_cups | 17/21 = 81.0 % | [60.0, 92.3] |
| tool | 072-b_toy_airplane | 29/62 = 46.8 % | [34.9, 59.0] |
| cell.fixtures | id | 133/216 = 61.6 % | [54.9, 67.8] |
| cell.fixtures | none | 129/208 = 62.0 % | [55.3, 68.3] |
| cell.fixtures | ood | 139/218 = 63.8 % | [57.2, 69.9] |
| cell.target | test | 197/324 = 60.8 % | [55.4, 66.0] |
| cell.target | train | 204/318 = 64.2 % | [58.7, 69.2] |
| cell.tool | test | 201/322 = 62.4 % | [57.0, 67.5] |
| cell.tool | train | 200/320 = 62.5 % | [57.1, 67.6] |


**ours36 alone on CORE36 (partial (494 of 1029)):**

| by | level | ours36 success | 95 % CI |
|---|---|---|---|
| family/stratum | reorientation/face | 22/81 = 27.2 % | [18.7, 37.7] |
| family/stratum | reorientation/yaw | 71/82 = 86.6 % | [77.6, 92.3] |
| family/stratum | repose/face | 20/75 = 26.7 % | [18.0, 37.6] |
| family/stratum | repose/yaw | 51/89 = 57.3 % | [46.9, 67.1] |
| family/stratum | reposition/None | 162/167 = 97.0 % | [93.2, 98.7] |
| constraint | low_block | 37/58 = 63.8 % | [50.9, 74.9] |
| constraint | low_rail | 16/25 = 64.0 % | [44.5, 79.8] |
| constraint | low_step | 80/116 = 69.0 % | [60.1, 76.7] |
| constraint | low_wall | 87/136 = 64.0 % | [55.6, 71.6] |
| constraint | none | 106/159 = 66.7 % | [59.0, 73.5] |
| height_mm | 0 | 106/159 = 66.7 % | [59.0, 73.5] |
| height_mm | 2 | 75/96 = 78.1 % | [68.9, 85.2] |
| height_mm | 5 | 39/83 = 47.0 % | [36.6, 57.6] |
| height_mm | 8 | 65/83 = 78.3 % | [68.3, 85.8] |
| height_mm | 10 | 41/73 = 56.2 % | [44.8, 67.0] |
| height/min-extent | 0.1-0.3 | 96/147 = 65.3 % | [57.3, 72.5] |
| height/min-extent | < 0.1 | 220/334 = 65.9 % | [60.6, 70.7] |
| height/min-extent | > 0.3 | 10/13 = 76.9 % | [49.7, 91.8] |
| target category | block | 49/73 = 67.1 % | [55.7, 76.8] |
| target category | bottle | 17/29 = 58.6 % | [40.7, 74.5] |
| target category | box | 99/154 = 64.3 % | [56.5, 71.4] |
| target category | container | 32/49 = 65.3 % | [51.3, 77.1] |
| target category | figure_toy | 82/124 = 66.1 % | [57.4, 73.9] |
| target category | vehicle_toy | 47/65 = 72.3 % | [60.4, 81.7] |
| tool | 004_sugar_box | 13/17 = 76.5 % | [52.7, 90.4] |
| tool | 005_tomato_soup_can | 4/12 = 33.3 % | [13.8, 60.9] |
| tool | 007_tuna_fish_can | 13/17 = 76.5 % | [52.7, 90.4] |
| tool | 011_banana | 10/19 = 52.6 % | [31.7, 72.7] |
| tool | 013_apple | 5/10 = 50.0 % | [23.7, 76.3] |
| tool | 026_sponge | 13/20 = 65.0 % | [43.3, 81.9] |
| tool | 030_fork | 14/17 = 82.4 % | [59.0, 93.8] |
| tool | 031_spoon | 9/13 = 69.2 % | [42.4, 87.3] |
| tool | 032_knife | 40/56 = 71.4 % | [58.5, 81.6] |
| tool | 037_scissors | 36/51 = 70.6 % | [57.0, 81.3] |
| tool | 040_large_marker | 11/17 = 64.7 % | [41.3, 82.7] |
| tool | 042_adjustable_wrench | 14/23 = 60.9 % | [40.8, 77.8] |
| tool | 043_phillips_screwdriver | 11/20 = 55.0 % | [34.2, 74.2] |
| tool | 044_flat_screwdriver | 9/10 = 90.0 % | [59.6, 98.2] |
| tool | 050_medium_clamp | 14/22 = 63.6 % | [43.0, 80.3] |
| tool | 051_large_clamp | 29/44 = 65.9 % | [51.1, 78.1] |
| tool | 055_baseball | 31/40 = 77.5 % | [62.5, 87.7] |
| tool | 056_tennis_ball | 10/16 = 62.5 % | [38.6, 81.5] |
| tool | 065-a_cups | 12/16 = 75.0 % | [50.5, 89.8] |
| tool | 072-b_toy_airplane | 28/54 = 51.9 % | [38.9, 64.6] |
| cell.fixtures | id | 107/168 = 63.7 % | [56.2, 70.6] |
| cell.fixtures | none | 106/159 = 66.7 % | [59.0, 73.5] |
| cell.fixtures | ood | 113/167 = 67.7 % | [60.2, 74.3] |
| cell.target | test | 159/245 = 64.9 % | [58.7, 70.6] |
| cell.target | train | 167/249 = 67.1 % | [61.0, 72.6] |
| cell.tool | test | 164/245 = 66.9 % | [60.8, 72.5] |
| cell.tool | train | 162/249 = 65.1 % | [59.0, 70.7] |


## 3. SMOKE36 (development set; paired against a2rk_ref and against each variant's parent)

| controller | success | 95 % CI | objects lost | status |
|---|---|---|---|---|
| a2rk_ref | 121/288 = 42.0 % | [36.5, 47.8] | 68 | final |
| ours36 | 133/288 = 46.2 % | [40.5, 52.0] | 39 | final |
| ours36_e0 | 53/108 = 49.1 % | [39.8, 58.4] | 20 | partial (108 of 288) |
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
| core | ours36 | 494 | 538824 | 0.7 % | 6.6 % | 0.1 % | 23156/98722 | 75566 | 0/0/0 | 6.22 | 352 | 19563 |
| smoke | ours36 | 287 | 356062 | 0.8 % | 9.4 % | 0.0 % | 15877/79602 | 63725 | 0/0/0 | 1.06 | 588 | 19093 |
| smoke | ours36_e0 | 107 | 127185 | 0.8 % | 5.9 % | 0.0 % | 9317/30585 | 21268 | 0/0/0 | 1.22 | 665 | 0 |
| smoke | ours36_legacyfilter | 113 | 129808 | 0.0 % | 0.0 % | 0.1 % | 9003/33259 | 24608 | 0/0/18 | 0.01 | 843 | 7190 |
| smoke | ours36_nostage | 149 | 200449 | 0.8 % | 6.1 % | 0.0 % | 9994/43191 | 33197 | 0/0/0 | 0.99 | 622 | 5180 |
| smoke | ours36_u | 213 | 263238 | 0.8 % | 7.3 % | 0.0 % | 11617/59465 | 47848 | 0/0/0 | 1.12 | 606 | 13325 |
| smoke | ours36_w32 | 287 | 364725 | 0.8 % | 6.5 % | 0.1 % | 21706/86546 | 64840 | 0/0/0 | 0.66 | 638 | 16171 |
| cross_dev | ours36 | 280 | 392845 | 0.7 % | 13.4 % | 0.1 % | 26386/78170 | 51784 | 0/0/0 | 19.10 | 221 | 14751 |
| cross_test | ours36 | 55 | 57616 | 0.8 % | 4.5 % | 0.0 % | 4072/14377 | 10305 | 0/0/0 | 9.55 | 322 | 1803 |
| factorial | ours36 | 10 | 2683 | 1.2 % | 5.7 % | 0.0 % | 161/857 | 696 | 0/0/0 | 0.00 | 561 | 293 |


## 5. FACTORIAL36: effector (tool / bare) x fixture (low fixture / none), paired by base trial

**ours36** (complete 2x2 quartets: 2 of 288 base trials):

| condition | success (all records) | success (complete quartets) | mean fixture-contact ticks (quartets) | status |
|---|---|---|---|---|
| tool_fix | 87/142 = 61.3 % | 2/2 = 100.0 % | 0.0 | partial (142 of 288) |
| tool_none | 2/4 = 50.0 % | 2/2 = 100.0 % | 0.0 | partial (4 of 288) |
| bare_fix | 3/3 = 100.0 % | 2/2 = 100.0 % | 0.0 | partial (3 of 288) |
| bare_none | 3/3 = 100.0 % | 2/2 = 100.0 % | 0.0 | partial (3 of 288) |


Fixture effect (tool) = +0.0 pp; fixture effect (bare) = +0.0 pp; difference of differences = +0.0 pp, task-group bootstrap 95 % CI [+0.0, +0.0] (1000 resamples over base ids). tool: fixture-assisted wins 0, fixture-induced losses 0, McNemar p = 1.000; bare: fixture-assisted wins 0, fixture-induced losses 0, McNemar p = 1.000.

## 6a. CROSS_TEST36 panels (task group x configuration under the frozen inner controller)

**ours36** (partial (55 of 500); 8 of 64 groups touched, 6 complete; uninformative complete groups (all success or all failure): 4 of 6; overall success 33/55 = 60.0 %):

| group | target | family | configs run | successes | note |
|---|---|---|---|---|---|
| x36t_000 | 008_pudding_box | reorientation | 8/8 | 4 |  |
| x36t_001 | 036_wood_block | repose | 8/8 | 0 | all failure |
| x36t_002 | 061_foam_brick | reposition | 7/7 | 7 | all success |
| x36t_003 | 071_nine_hole_peg_test | reorientation | 8/8 | 0 | all failure |
| x36t_004 | 073-a_lego_duplo | repose | 8/8 | 6 |  |
| x36t_005 | 073-e_lego_duplo | reorientation | 8/8 | 8 | all success |
| x36t_006 | COAST_GUARD_BOAT | repose | 4/8 | 4 |  |
| x36t_007 | Wrigley_Orbit_Mint_Varie | reposition | 4/8 | 4 |  |


Per configuration (grasp id):

| configuration | success |
|---|---|
| 006_mustard_bottle:g0 | 0/1 = 0.0 % |
| 006_mustard_bottle:g1 | 0/1 = 0.0 % |
| 009_gelatin_box:g0 | 0/1 = 0.0 % |
| 009_gelatin_box:g1 | 0/1 = 0.0 % |
| 009_gelatin_box:g2 | 0/1 = 0.0 % |
| 009_gelatin_box:g3 | 1/1 = 100.0 % |
| 010_potted_meat_can:g0 | 1/1 = 100.0 % |
| 010_potted_meat_can:g2 | 1/1 = 100.0 % |
| 012_strawberry:g0 | 1/1 = 100.0 % |
| 012_strawberry:g3 | 1/1 = 100.0 % |
| 013_apple:g0 | 0/1 = 0.0 % |
| 013_apple:g2 | 0/1 = 0.0 % |
| 014_lemon:g0 | 1/1 = 100.0 % |
| 016_pear:g1 | 1/1 = 100.0 % |
| 016_pear:g3 | 1/1 = 100.0 % |
| 017_orange:g0 | 1/2 = 50.0 % |
| 017_orange:g1 | 2/3 = 66.7 % |
| 017_orange:g2 | 0/1 = 0.0 % |
| 017_orange:g3 | 2/2 = 100.0 % |
| 018_plum:g0 | 1/1 = 100.0 % |
| 018_plum:g2 | 1/1 = 100.0 % |
| 024_bowl:g2 | 0/1 = 0.0 % |
| 024_bowl:g3 | 0/1 = 0.0 % |
| 025_mug:g0 | 0/1 = 0.0 % |
| 025_mug:g1 | 1/1 = 100.0 % |
| 028_skillet_lid:g0 | 1/1 = 100.0 % |
| 029_plate:g1 | 1/1 = 100.0 % |
| 029_plate:g2 | 1/1 = 100.0 % |
| 030_fork:g1 | 0/1 = 0.0 % |
| 030_fork:g2 | 0/1 = 0.0 % |
| 032_knife:g1 | 1/1 = 100.0 % |
| 032_knife:g2 | 1/1 = 100.0 % |
| 035_power_drill:g0 | 1/1 = 100.0 % |
| 035_power_drill:g1 | 1/1 = 100.0 % |
| 035_power_drill:g2 | 0/1 = 0.0 % |
| 035_power_drill:g3 | 0/1 = 0.0 % |
| 038_padlock:g0 | 0/1 = 0.0 % |
| 038_padlock:g1 | 0/1 = 0.0 % |
| 040_large_marker:g1 | 1/1 = 100.0 % |
| 040_large_marker:g2 | 1/1 = 100.0 % |
| 048_hammer:g1 | 1/1 = 100.0 % |
| 048_hammer:g2 | 1/1 = 100.0 % |
| 052_extra_large_clamp:g0 | 1/1 = 100.0 % |
| 052_extra_large_clamp:g2 | 1/1 = 100.0 % |
| 052_extra_large_clamp:g3 | 3/3 = 100.0 % |
| 054_softball:g0 | 0/1 = 0.0 % |
| 054_softball:g2 | 0/1 = 0.0 % |
| 072-c_toy_airplane:g0 | 1/1 = 100.0 % |
| 072-c_toy_airplane:g2 | 0/1 = 0.0 % |

Per tool and per grasp family:

| tool | success |
|---|---|
| 006_mustard_bottle | 0/2 = 0.0 % |
| 009_gelatin_box | 1/4 = 25.0 % |
| 010_potted_meat_can | 2/2 = 100.0 % |
| 012_strawberry | 2/2 = 100.0 % |
| 013_apple | 0/2 = 0.0 % |
| 014_lemon | 1/1 = 100.0 % |
| 016_pear | 2/2 = 100.0 % |
| 017_orange | 5/8 = 62.5 % |
| 018_plum | 2/2 = 100.0 % |
| 024_bowl | 0/2 = 0.0 % |
| 025_mug | 1/2 = 50.0 % |
| 028_skillet_lid | 1/1 = 100.0 % |
| 029_plate | 2/2 = 100.0 % |
| 030_fork | 0/2 = 0.0 % |
| 032_knife | 2/2 = 100.0 % |
| 035_power_drill | 2/4 = 50.0 % |
| 038_padlock | 0/2 = 0.0 % |
| 040_large_marker | 2/2 = 100.0 % |
| 048_hammer | 2/2 = 100.0 % |
| 052_extra_large_clamp | 5/5 = 100.0 % |
| 054_softball | 0/2 = 0.0 % |
| 072-c_toy_airplane | 1/2 = 50.0 % |

| grasp family | success |
|---|---|
| A-handle | 7/12 = 58.3 % |
| A-head | 7/12 = 58.3 % |
| T-handle | 7/13 = 53.8 % |
| T-head | 9/14 = 64.3 % |
| T-mid | 3/4 = 75.0 % |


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
