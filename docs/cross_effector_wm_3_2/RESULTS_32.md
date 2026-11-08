# Phase 3.2 results — physically grasped tools at scale (17 tool categories, affordance-diverse grasps, 15 objects, 8 constraint types)

Updated 2026-11-08 13:51 CET. **Status: PARTIAL 13:55: matrix 420/1176 physical records.** Built by `scripts/v32/page32.py` from the records on disk (commit 6f2c68d; grasp bank sha ba76751c1fe6; manifest sha 2d50ede3d1cd, 1176 trials per condition). Plan: `PLAN_32.md`; log: `RUN_LOG_32.md`.

## 1. Tool categories and grasp banks
| tool | category | mass (kg, est.) | screened → acquired → stable → clusters | stable by family | included | bank (seen / held-out) | held-out family | matrix grasps (seen + held-out) |
|---|---|---|---|---|---|---|---|---|
| 030_fork | fork | 0.014 | 128 → 50 → 49 → 43 | A-handle 14, T-handle 12, T-head 8, T-mid 9 | yes | 10 / 4 | T-handle | 3 + 3 |
| 031_spoon | spoon | 0.026 | 128 → 58 → 51 → 43 | A-handle 12, T-handle 14, T-head 10, T-mid 7 | yes | 10 / 4 | T-handle | 3 + 3 |
| 032_knife | knife | 0.013 | 128 → 59 → 53 → 42 | A-head 10, T-handle 12, T-head 11, T-mid 9 | yes | 10 / 4 | A-head | 3 + 3 |
| 033_spatula | spatula | 0.122 | 128 → 29 → 26 → 20 | T-handle 12, T-mid 8 | yes | 7 / 7 | T-mid | 3 + 3 |
| 035_power_drill | drill | 0.423 | 128 → 57 → 24 → 16 | T-handle 10, T-mid 6 | yes | 6 / 8 | T-handle | 3 + 3 |
| 037_scissors | scissors | 0.044 | 128 → 66 → 55 → 39 | A-head 9, T-handle 9, T-head 14, T-mid 7 | yes | 11 / 3 | T-mid | 3 + 3 |
| 040_large_marker | rod | 0.011 | 128 → 52 → 50 → 14 | A-handle 4, T-handle 7, T-head 2, T-mid 1 | yes | 12 / 2 | T-head | 3 + 2 |
| 042_adjustable_wrench | wrench | 0.027 | 128 → 49 → 35 → 32 | A-handle 7, T-handle 13, T-head 8, T-mid 4 | yes | 10 / 4 | A-handle | 3 + 3 |
| 043_phillips_screwdriver | screwdriver | 0.038 | 128 → 71 → 66 → 53 | A-head 16, T-handle 12, T-head 13, T-mid 12 | yes | 10 / 4 | A-head | 3 + 3 |
| 044_flat_screwdriver | screwdriver | 0.038 | 128 → 63 → 52 → 44 | A-head 6, T-handle 12, T-head 12, T-mid 14 | yes | 10 / 4 | A-head | 3 + 3 |
| 048_hammer | hammer | 0.273 | 128 → 68 → 37 → 30 | A-handle 3, T-handle 17, T-head 3, T-mid 7 | yes | 11 / 3 | A-handle | 3 + 3 |
| 050_medium_clamp | spring_clamp | 0.025 | 128 → 0 → 0 → 0 | — | no: 0 clusters in 0 families (rule: >= 3 in >= 2) | — | — | — |
| 051_large_clamp | spring_clamp | 0.128 | 128 → 6 → 3 → 2 | T-mid 2 | no: 2 clusters in 1 families (rule: >= 3 in >= 2) | — | — | — |
| 052_extra_large_clamp | spring_clamp | 0.205 | 128 → 3 → 1 → 1 | T-mid 1 | no: 1 clusters in 1 families (rule: >= 3 in >= 2) | — | — | — |
| 011_banana | elongated_fruit | 0.086 | 128 → 0 → 0 → 0 | — | no: 0 clusters in 0 families (rule: >= 3 in >= 2) | — | — | — |
| 006_mustard_bottle | bottle | 0.234 | 128 → 106 → 31 → 21 | A-handle 6, T-handle 15 | yes | 8 / 6 | A-handle | 3 + 3 |
| 025_mug | mug | 0.166 | 128 → 81 → 43 → 24 | A-handle 13, T-handle 11 | yes | 7 / 7 | T-handle | 3 + 3 |
| 038_padlock | padlock | 0.020 | 128 → 60 → 59 → 44 | A-handle 16, T-handle 10, T-head 10, T-mid 8 | yes | 11 / 3 | T-mid | 3 + 3 |
| 028_skillet_lid | lid | 0.682 | 60 → 0 → 0 → 0 | — | no: 0 clusters in 0 families (rule: >= 3 in >= 2) | — | — | — |
| 021_bleach_cleanser | bottle_with_handle | 0.362 | 128 → 2 → 1 → 1 | T-handle 1 | no: 1 clusters in 1 families (rule: >= 3 in >= 2) | — | — | — |
| 022_windex_bottle | spray_bottle | 0.389 | 128 → 9 → 6 → 4 | T-handle 3, T-mid 1 | yes | 4 / 0 | — | 3 + 0 |
| 072-c_toy_airplane | toy_bolt | 0.015 | 128 → 83 → 72 → 63 | A-handle 24, T-handle 16, T-head 12, T-mid 11 | yes | 10 / 4 | T-handle | 3 + 3 |
| 065-a_cups | cup | 0.042 | 128 → 87 → 85 → 69 | A-head 24, T-handle 18, T-head 17, T-mid 10 | yes | 11 / 3 | T-head | 3 + 3 |

## 2. Physical play
Total 607,231 ticks.

| tool | runs | ticks | scenes | acquisitions ok / attempted | drops in play |
|---|---|---|---|---|---|
| 030_fork | 3 | 38,243 | 16 | 14 / 16 | 88 |
| 031_spoon | 3 | 35,999 | 12 | 11 / 12 | 26 |
| 032_knife | 3 | 34,131 | 16 | 15 / 16 | 59 |
| 033_spatula | 3 | 38,225 | 13 | 12 / 13 | 4 |
| 035_power_drill | 3 | 36,115 | 25 | 18 / 25 | 80 |
| 037_scissors | 3 | 39,322 | 12 | 12 / 12 | 54 |
| 040_large_marker | 3 | 35,921 | 13 | 12 / 13 | 85 |
| 042_adjustable_wrench | 3 | 33,915 | 28 | 21 / 28 | 194 |
| 043_phillips_screwdriver | 3 | 33,382 | 16 | 14 / 16 | 47 |
| 044_flat_screwdriver | 3 | 34,396 | 13 | 13 / 13 | 60 |
| 048_hammer | 3 | 34,687 | 14 | 13 / 14 | 16 |
| 006_mustard_bottle | 3 | 35,219 | 21 | 19 / 21 | 139 |
| 025_mug | 3 | 31,612 | 16 | 16 / 16 | 75 |
| 038_padlock | 3 | 35,443 | 17 | 15 / 17 | 35 |
| 022_windex_bottle | 3 | 37,940 | 17 | 16 / 17 | 27 |
| 072-c_toy_airplane | 3 | 37,020 | 19 | 18 / 19 | 13 |
| 065-a_cups | 3 | 35,661 | 13 | 13 / 13 | 5 |

## 3. World model W32
W32 = Phase 3.1 architecture trained from scratch on the 3.2 play data (619,059 ticks, 12415 episodes, 17 tools, 15 objects; 29 min GPU).

| regime | horizon | object rotation (°) | object position (cm) | tool-in-hand (mm / °) | constant-relative baseline (mm / °) | n |
|---|---|---|---|---|---|---|
| all | h1 | 0.91 | 0.11 | 0.68 / 0.57 | 0.67 / 0.57 | 1024 |
| all | h5 | 3.55 | 0.40 | 1.80 / 1.69 | 1.77 / 1.69 | 1024 |
| all | h10 | 6.10 | 0.71 | 2.94 / 3.05 | 2.86 / 3.08 | 1024 |
| contact | h1 | 1.86 | 0.20 | 1.11 / 0.93 | 1.13 / 0.95 | 1024 |
| contact | h5 | 5.71 | 0.67 | 2.80 / 2.75 | 2.83 / 2.85 | 1024 |
| contact | h10 | 8.67 | 1.10 | 3.96 / 3.92 | 3.89 / 4.02 | 1024 |
| slip windows | h1 | 1.20 | 0.14 | 1.54 / 1.38 | 1.62 / 1.43 | 1024 |
| slip windows | h5 | 4.60 | 0.57 | 4.56 / 4.51 | 4.93 / 4.83 | 1024 |
| slip windows | h10 | 8.42 | 1.12 | 7.83 / 8.15 | 8.60 / 8.83 | 1024 |
| no-slip windows | h1 | 0.99 | 0.11 | 0.31 / 0.21 | 0.27 / 0.19 | 1024 |
| no-slip windows | h5 | 3.12 | 0.36 | 0.66 / 0.47 | 0.41 / 0.31 | 1024 |
| no-slip windows | h10 | 5.25 | 0.62 | 0.90 / 0.68 | 0.39 / 0.37 | 1024 |

## 4. Physical grasp vs frozen tool × seen / held-out grasp families (same W32 checkpoint, same MPC, same saved post-transport state)
Manipulation SR = task criterion (30° / 3 cm, 3 settled ticks) AND the tool retained (no drop) over valid trials; end-to-end counts acquisition failures and invalid starts as failures.

| condition × grasp split | requested | acquisition failed | invalid start | manipulation SR over valid [95 % Wilson] | task-only SR | end-to-end over requested |
|---|---|---|---|---|---|---|
| physical · seen grasps (ID) | 214 | 24 | 50 | 72/140 = 51.4 % [43.2, 59.6] | 72/140 = 51.4 % | 106/214 = 49.5 % |
| physical · held-out grasp families (OOD) | 207 | 17 | 54 | 68/136 = 50.0 % [41.7, 58.3] | 68/136 = 50.0 % | 100/207 = 48.3 % |
| physical · all | 421 | 41 | 104 | 140/276 = 50.7 % [44.9, 56.6] | 140/276 = 50.7 % | 206/421 = 48.9 % |
| frozen · seen grasps (ID) | 211 | 24 | 51 | 73/136 = 53.7 % [45.3, 61.8] | 73/136 = 53.7 % | 104/211 = 49.3 % |
| frozen · held-out grasp families (OOD) | 205 | 17 | 50 | 78/138 = 56.5 % [48.2, 64.5] | 78/138 = 56.5 % | 111/205 = 54.1 % |
| frozen · all | 416 | 41 | 101 | 151/274 = 55.1 % [49.2, 60.9] | 151/274 = 55.1 % | 215/416 = 51.7 % |

| paired physical − frozen | pairs (both valid) | physical / frozen SR | Δ (pp) [paired bootstrap 95 %] | discordant (physical only / frozen only) | McNemar p |
|---|---|---|---|---|---|
| seen grasps | 124 | 53.2 / 51.6 | +1.6 [-4.8, +7.3] | 8 / 6 | 0.791 |
| held-out families | 124 | 50.8 / 57.3 | -6.5 [-14.5, +0.8] | 8 / 16 | 0.152 |
| all | 248 | 52.0 / 54.4 | -2.4 [-7.3, +2.4] | 16 / 22 | 0.418 |

### Seen vs held-out grasp of the same tool on the same scene (physical)
101 scenes with both grasps valid: seen 50.5 % vs held-out 46.5 %; Δ = +4.0 pp [-4.0, +11.9], discordant 10 / 6, McNemar p = 0.454.

### By tool
| tool | valid (physical / frozen) | physical SR | frozen SR | paired Δ (pp, n pairs) | physical drops | slip events |
|---|---|---|---|---|---|---|
| 030_fork | 54 / 57 | 24/54 = 44.4 % | 30/57 = 52.6 % | -9.6 (52) | 6 | 32 |
| 031_spoon | 51 / 52 | 28/51 = 54.9 % | 29/52 = 55.8 % | +6.4 (47) | 6 | 32 |
| 032_knife | 51 / 51 | 25/51 = 49.0 % | 26/51 = 51.0 % | +2.1 (47) | 8 | 40 |
| 033_spatula | 50 / 44 | 23/50 = 46.0 % | 24/44 = 54.5 % | -9.8 (41) | 3 | 47 |
| 035_power_drill | 26 / 32 | 12/26 = 46.2 % | 20/32 = 62.5 % | -20.0 (25) | 10 | 24 |
| 037_scissors | 41 / 37 | 27/41 = 65.9 % | 21/37 = 56.8 % | +11.4 (35) | 1 | 26 |
| 040_large_marker | 3 / 1 | 1/3 = 33.3 % | 1/1 = 100.0 % | +0.0 (1) | 2 | 2 |

### By grasp family / affordance (which end of the tool faces the object)
| grasp family | valid (physical / frozen) | physical SR | frozen SR | paired Δ (pp, n pairs) | physical drops | slip events |
|---|---|---|---|---|---|---|
| A-handle · conventional tip | 23 / 20 | 14/23 = 60.9 % | 13/20 = 65.0 % | +5.0 (20) | 3 | 13 |
| A-head · unconventional tip | 34 / 35 | 17/34 = 50.0 % | 19/35 = 54.3 % | +0.0 (32) | 6 | 29 |
| T-handle · conventional end | 115 / 114 | 52/115 = 45.2 % | 63/114 = 55.3 % | -9.7 (103) | 17 | 91 |
| T-head · unconventional end | 30 / 28 | 18/30 = 60.0 % | 15/28 = 53.6 % | +3.6 (28) | 1 | 21 |
| T-mid · both ends | 74 / 77 | 39/74 = 52.7 % | 41/77 = 53.2 % | +3.1 (65) | 9 | 49 |

### By constraint type
| constraint | valid (physical / frozen) | physical SR | frozen SR | paired Δ (pp, n pairs) | physical drops | slip events |
|---|---|---|---|---|---|---|
| block | 35 / 36 | 14/35 = 40.0 % | 19/36 = 52.8 % | -12.9 (31) | 3 | 26 |
| channel | 30 / 28 | 13/30 = 43.3 % | 13/28 = 46.4 % | -3.8 (26) | 5 | 24 |
| corner | 31 / 29 | 15/31 = 48.4 % | 14/29 = 48.3 % | +0.0 (29) | 8 | 24 |
| gap | 35 / 36 | 22/35 = 62.9 % | 23/36 = 63.9 % | -3.0 (33) | 3 | 23 |
| none | 36 / 39 | 15/36 = 41.7 % | 23/39 = 59.0 % | -6.5 (31) | 3 | 26 |
| rail | 33 / 36 | 20/33 = 60.6 % | 21/36 = 58.3 % | +0.0 (32) | 4 | 24 |
| step | 38 / 34 | 21/38 = 55.3 % | 17/34 = 50.0 % | +6.1 (33) | 6 | 30 |
| wall | 38 / 36 | 20/38 = 52.6 % | 21/36 = 58.3 % | +0.0 (33) | 4 | 26 |

### By task family
| task family | valid (physical / frozen) | physical SR | frozen SR | paired Δ (pp, n pairs) | physical drops | slip events |
|---|---|---|---|---|---|---|
| reorientation | 113 / 114 | 45/113 = 39.8 % | 59/114 = 51.8 % | -8.6 (105) | 20 | 91 |
| repose | 83 / 80 | 20/83 = 24.1 % | 18/80 = 22.5 % | +2.9 (70) | 13 | 65 |
| reposition | 80 / 80 | 75/80 = 93.8 % | 74/80 = 92.5 % | +1.4 (73) | 3 | 47 |

### By object
| object | valid (physical / frozen) | physical SR | frozen SR | paired Δ (pp, n pairs) | physical drops | slip events |
|---|---|---|---|---|---|---|
| 003_cracker_box | 22 / 22 | 9/22 = 40.9 % | 9/22 = 40.9 % | +0.0 (22) | 4 | 18 |
| 008_pudding_box | 21 / 21 | 8/21 = 38.1 % | 8/21 = 38.1 % | -5.0 (20) | 5 | 14 |
| 036_wood_block | 21 / 16 | 13/21 = 61.9 % | 11/16 = 68.8 % | +6.2 (16) | 1 | 14 |
| 061_foam_brick | 17 / 20 | 11/17 = 64.7 % | 10/20 = 50.0 % | +12.5 (16) | 2 | 9 |
| 071_nine_hole_peg_test | 20 / 17 | 13/20 = 65.0 % | 12/17 = 70.6 % | -5.9 (17) | 3 | 13 |
| 073-a_lego_duplo | 20 / 16 | 10/20 = 50.0 % | 12/16 = 75.0 % | -6.7 (15) | 3 | 14 |
| 3D_Dollhouse_Swing | 16 / 15 | 7/16 = 43.8 % | 8/15 = 53.3 % | -13.3 (15) | 3 | 13 |
| BlackBlack_Nintendo_3DSX | 22 / 23 | 10/22 = 45.5 % | 13/23 = 56.5 % | -9.1 (22) | 3 | 18 |
| COAST_GUARD_BOAT | 15 / 16 | 10/15 = 66.7 % | 12/16 = 75.0 % | +0.0 (14) | 1 | 10 |
| Circo_Fish_Toothbrush_Ho | 14 / 16 | 5/14 = 35.7 % | 6/16 = 37.5 % | +0.0 (13) | 3 | 13 |
| Ecoforms_Plant_Container | 17 / 16 | 11/17 = 64.7 % | 10/16 = 62.5 % | +7.7 (13) | 2 | 15 |
| Great_Dinos_Triceratops_ | 12 / 17 | 6/12 = 50.0 % | 10/17 = 58.8 % | -8.3 (12) | 2 | 10 |
| Lego_Friends_Mia | 22 / 23 | 8/22 = 36.4 % | 11/23 = 47.8 % | -9.1 (22) | 3 | 17 |
| Schleich_African_Black_R | 17 / 16 | 8/17 = 47.1 % | 7/16 = 43.8 % | +0.0 (13) | 1 | 15 |
| Thomas_Friends_Woodan_Ra | 20 / 20 | 11/20 = 55.0 % | 12/20 = 60.0 % | +0.0 (18) | 0 | 10 |

## 5. Controls
_Not run yet._

