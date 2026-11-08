# Phase 3.2 results — physically grasped tools at scale (17 tool categories, affordance-diverse grasps, 15 objects, 8 constraint types)

Updated 2026-11-08 14:47 CET. **Status: PARTIAL.** Built by `scripts/v32/page32.py` from the records on disk (commit 1a68283; grasp bank sha ba76751c1fe6; manifest sha 2d50ede3d1cd, 1176 trials per condition). Plan: `PLAN_32.md`; log: `RUN_LOG_32.md`.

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
| physical · seen grasps (ID) | 330 | 28 | 78 | 110/224 = 49.1 % [42.6, 55.6] | 110/224 = 49.1 % | 161/330 = 48.8 % |
| physical · held-out grasp families (OOD) | 309 | 27 | 80 | 99/202 = 49.0 % [42.2, 55.9] | 99/202 = 49.0 % | 146/309 = 47.2 % |
| physical · all | 639 | 55 | 158 | 209/426 = 49.1 % [44.3, 53.8] | 209/426 = 49.1 % | 307/639 = 48.0 % |
| frozen · seen grasps (ID) | 326 | 28 | 80 | 115/218 = 52.8 % [46.1, 59.3] | 115/218 = 52.8 % | 165/326 = 50.6 % |
| frozen · held-out grasp families (OOD) | 305 | 27 | 72 | 122/206 = 59.2 % [52.4, 65.7] | 122/206 = 59.2 % | 168/305 = 55.1 % |
| frozen · all | 631 | 55 | 152 | 237/424 = 55.9 % [51.1, 60.5] | 237/424 = 55.9 % | 333/631 = 52.8 % |

| paired physical − frozen | pairs (both valid) | physical / frozen SR | Δ (pp) [paired bootstrap 95 %] | discordant (physical only / frozen only) | McNemar p |
|---|---|---|---|---|---|
| seen grasps | 200 | 49.5 / 51.0 | -1.5 [-7.0, +3.5] | 13 / 16 | 0.711 |
| held-out families | 184 | 49.5 / 58.7 | -9.2 [-15.2, -2.7] | 9 / 26 | 0.006 |
| all | 384 | 49.5 / 54.7 | -5.2 [-9.4, -1.0] | 22 / 42 | 0.017 |

### Seen vs held-out grasp of the same tool on the same scene (physical)
162 scenes with both grasps valid: seen 48.8 % vs held-out 47.5 %; Δ = +1.2 pp [-5.6, +8.0], discordant 17 / 15, McNemar p = 0.860.

### By tool
| tool | valid (physical / frozen) | physical SR | frozen SR | paired Δ (pp, n pairs) | physical drops | slip events |
|---|---|---|---|---|---|---|
| 030_fork | 54 / 57 | 24/54 = 44.4 % | 30/57 = 52.6 % | -9.6 (52) | 6 | 32 |
| 031_spoon | 52 / 53 | 28/52 = 53.8 % | 29/53 = 54.7 % | +6.2 (48) | 6 | 33 |
| 032_knife | 51 / 51 | 25/51 = 49.0 % | 26/51 = 51.0 % | +2.1 (47) | 8 | 40 |
| 033_spatula | 50 / 44 | 23/50 = 46.0 % | 24/44 = 54.5 % | -9.8 (41) | 3 | 47 |
| 035_power_drill | 26 / 32 | 12/26 = 46.2 % | 20/32 = 62.5 % | -20.0 (25) | 10 | 24 |
| 037_scissors | 50 / 48 | 30/50 = 60.0 % | 24/48 = 50.0 % | +13.6 (44) | 1 | 32 |
| 040_large_marker | 34 / 35 | 14/34 = 41.2 % | 17/35 = 48.6 % | -12.9 (31) | 12 | 24 |
| 042_adjustable_wrench | 51 / 55 | 21/51 = 41.2 % | 34/55 = 61.8 % | -18.0 (50) | 12 | 43 |
| 043_phillips_screwdriver | 53 / 45 | 29/53 = 54.7 % | 31/45 = 68.9 % | -9.3 (43) | 8 | 38 |
| 044_flat_screwdriver | 5 / 4 | 3/5 = 60.0 % | 2/4 = 50.0 % | +33.3 (3) | 1 | 5 |

### By grasp family / affordance (which end of the tool faces the object)
| grasp family | valid (physical / frozen) | physical SR | frozen SR | paired Δ (pp, n pairs) | physical drops | slip events |
|---|---|---|---|---|---|---|
| A-handle · conventional tip | 53 / 56 | 27/53 = 50.9 % | 37/56 = 66.1 % | -13.5 (52) | 11 | 39 |
| A-head · unconventional tip | 59 / 56 | 32/59 = 54.2 % | 36/56 = 64.3 % | -5.8 (52) | 12 | 46 |
| T-handle · conventional end | 148 / 143 | 67/148 = 45.3 % | 76/143 = 53.1 % | -7.6 (131) | 19 | 114 |
| T-head · unconventional end | 64 / 64 | 32/64 = 50.0 % | 33/64 = 51.6 % | -1.7 (60) | 13 | 45 |
| T-mid · both ends | 102 / 105 | 51/102 = 50.0 % | 55/105 = 52.4 % | +1.1 (89) | 12 | 74 |

### By constraint type
| constraint | valid (physical / frozen) | physical SR | frozen SR | paired Δ (pp, n pairs) | physical drops | slip events |
|---|---|---|---|---|---|---|
| block | 55 / 57 | 22/55 = 40.0 % | 29/57 = 50.9 % | -7.8 (51) | 8 | 40 |
| channel | 45 / 42 | 23/45 = 51.1 % | 22/42 = 52.4 % | -2.6 (39) | 8 | 37 |
| corner | 48 / 45 | 21/48 = 43.8 % | 21/45 = 46.7 % | -2.3 (44) | 13 | 39 |
| gap | 50 / 52 | 31/50 = 62.0 % | 34/52 = 65.4 % | -4.3 (46) | 4 | 35 |
| none | 56 / 62 | 23/56 = 41.1 % | 40/62 = 64.5 % | -15.7 (51) | 6 | 39 |
| rail | 53 / 59 | 25/53 = 47.2 % | 35/59 = 59.3 % | -11.5 (52) | 10 | 40 |
| step | 57 / 49 | 32/57 = 56.1 % | 25/49 = 51.0 % | +2.1 (47) | 8 | 44 |
| wall | 62 / 58 | 32/62 = 51.6 % | 31/58 = 53.4 % | +1.9 (54) | 10 | 44 |

### By task family
| task family | valid (physical / frozen) | physical SR | frozen SR | paired Δ (pp, n pairs) | physical drops | slip events |
|---|---|---|---|---|---|---|
| reorientation | 173 / 176 | 65/173 = 37.6 % | 88/176 = 50.0 % | -9.9 (162) | 36 | 142 |
| repose | 127 / 124 | 30/127 = 23.6 % | 33/124 = 26.6 % | +0.0 (110) | 22 | 103 |
| reposition | 126 / 124 | 114/126 = 90.5 % | 116/124 = 93.5 % | -3.6 (112) | 9 | 73 |

### By object
| object | valid (physical / frozen) | physical SR | frozen SR | paired Δ (pp, n pairs) | physical drops | slip events |
|---|---|---|---|---|---|---|
| 003_cracker_box | 33 / 33 | 11/33 = 33.3 % | 13/33 = 39.4 % | -6.1 (33) | 6 | 29 |
| 008_pudding_box | 34 / 33 | 13/34 = 38.2 % | 14/33 = 42.4 % | -3.2 (31) | 9 | 25 |
| 036_wood_block | 32 / 25 | 21/32 = 65.6 % | 19/25 = 76.0 % | +0.0 (25) | 3 | 21 |
| 061_foam_brick | 22 / 27 | 11/22 = 50.0 % | 14/27 = 51.9 % | +0.0 (21) | 5 | 14 |
| 071_nine_hole_peg_test | 35 / 31 | 22/35 = 62.9 % | 22/31 = 71.0 % | -7.1 (28) | 7 | 24 |
| 073-a_lego_duplo | 28 / 24 | 14/28 = 50.0 % | 18/24 = 75.0 % | -13.6 (22) | 5 | 18 |
| 3D_Dollhouse_Swing | 26 / 26 | 12/26 = 46.2 % | 16/26 = 61.5 % | -15.4 (26) | 5 | 20 |
| BlackBlack_Nintendo_3DSX | 34 / 35 | 17/34 = 50.0 % | 21/35 = 60.0 % | -8.8 (34) | 4 | 28 |
| COAST_GUARD_BOAT | 25 / 26 | 14/25 = 56.0 % | 17/26 = 65.4 % | -4.2 (24) | 3 | 18 |
| Circo_Fish_Toothbrush_Ho | 27 / 28 | 12/27 = 44.4 % | 12/28 = 42.9 % | +0.0 (23) | 5 | 23 |
| Ecoforms_Plant_Container | 26 / 23 | 13/26 = 50.0 % | 13/23 = 56.5 % | +0.0 (19) | 4 | 21 |
| Great_Dinos_Triceratops_ | 20 / 27 | 10/20 = 50.0 % | 15/27 = 55.6 % | -5.0 (20) | 3 | 16 |
| Lego_Friends_Mia | 32 / 33 | 11/32 = 34.4 % | 13/33 = 39.4 % | -3.1 (32) | 5 | 24 |
| Schleich_African_Black_R | 25 / 25 | 14/25 = 56.0 % | 14/25 = 56.0 % | -4.8 (21) | 1 | 22 |
| Thomas_Friends_Woodan_Ra | 27 / 28 | 14/27 = 51.9 % | 16/28 = 57.1 % | -4.0 (25) | 2 | 15 |

## 5. Controls
_Not run yet._

