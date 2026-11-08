# Phase 3.2 results — physically grasped tools at scale (17 tool categories, affordance-diverse grasps, 15 objects, 8 constraint types)

Updated 2026-11-08 15:48 CET. **Status: PARTIAL.** Built by `scripts/v32/page32.py` from the records on disk (commit 16336e0; grasp bank sha ba76751c1fe6; manifest sha 2d50ede3d1cd, 1176 trials per condition). Plan: `PLAN_32.md`; log: `RUN_LOG_32.md`.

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
| physical · seen grasps (ID) | 441 | 30 | 104 | 150/307 = 48.9 % [43.3, 54.4] | 150/307 = 48.9 % | 213/441 = 48.3 % |
| physical · held-out grasp families (OOD) | 426 | 33 | 117 | 138/276 = 50.0 % [44.1, 55.9] | 138/276 = 50.0 % | 203/426 = 47.7 % |
| physical · all | 867 | 63 | 221 | 288/583 = 49.4 % [45.4, 53.4] | 288/583 = 49.4 % | 416/867 = 48.0 % |
| frozen · seen grasps (ID) | 439 | 30 | 102 | 164/307 = 53.4 % [47.8, 58.9] | 164/307 = 53.4 % | 225/439 = 51.3 % |
| frozen · held-out grasp families (OOD) | 420 | 33 | 105 | 164/282 = 58.2 % [52.3, 63.8] | 164/282 = 58.2 % | 233/420 = 55.5 % |
| frozen · all | 859 | 63 | 207 | 328/589 = 55.7 % [51.7, 59.6] | 328/589 = 55.7 % | 458/859 = 53.3 % |

| paired physical − frozen | pairs (both valid) | physical / frozen SR | Δ (pp) [paired bootstrap 95 %] | discordant (physical only / frozen only) | McNemar p |
|---|---|---|---|---|---|
| seen grasps | 279 | 48.4 / 52.0 | -3.6 [-7.9, +1.1] | 16 / 26 | 0.164 |
| held-out families | 247 | 50.2 / 57.5 | -7.3 [-12.6, -2.0] | 14 / 32 | 0.011 |
| all | 526 | 49.2 / 54.6 | -5.3 [-8.7, -1.9] | 30 / 58 | 0.004 |

### Seen vs held-out grasp of the same tool on the same scene (physical)
223 scenes with both grasps valid: seen 47.5 % vs held-out 48.4 %; Δ = -0.9 pp [-7.2, +5.8], discordant 26 / 28, McNemar p = 0.892.

### By tool
| tool | valid (physical / frozen) | physical SR | frozen SR | paired Δ (pp, n pairs) | physical drops | slip events |
|---|---|---|---|---|---|---|
| 006_mustard_bottle | 39 / 43 | 18/39 = 46.2 % | 26/43 = 60.5 % | -11.8 (34) | 15 | 34 |
| 025_mug | 13 / 12 | 8/13 = 61.5 % | 8/12 = 66.7 % | +0.0 (10) | 3 | 10 |
| 030_fork | 54 / 57 | 24/54 = 44.4 % | 30/57 = 52.6 % | -9.6 (52) | 6 | 32 |
| 031_spoon | 52 / 53 | 28/52 = 53.8 % | 29/53 = 54.7 % | +6.2 (48) | 6 | 33 |
| 032_knife | 51 / 51 | 25/51 = 49.0 % | 26/51 = 51.0 % | +2.1 (47) | 8 | 40 |
| 033_spatula | 50 / 44 | 23/50 = 46.0 % | 24/44 = 54.5 % | -9.8 (41) | 3 | 47 |
| 035_power_drill | 26 / 32 | 12/26 = 46.2 % | 20/32 = 62.5 % | -20.0 (25) | 10 | 24 |
| 037_scissors | 50 / 48 | 30/50 = 60.0 % | 24/48 = 50.0 % | +13.6 (44) | 1 | 32 |
| 040_large_marker | 34 / 35 | 14/34 = 41.2 % | 17/35 = 48.6 % | -12.9 (31) | 12 | 24 |
| 042_adjustable_wrench | 51 / 55 | 21/51 = 41.2 % | 34/55 = 61.8 % | -18.0 (50) | 12 | 43 |
| 043_phillips_screwdriver | 58 / 54 | 30/58 = 51.7 % | 32/54 = 59.3 % | -7.7 (52) | 9 | 42 |
| 044_flat_screwdriver | 53 / 55 | 28/53 = 52.8 % | 32/55 = 58.2 % | -7.8 (51) | 2 | 38 |
| 048_hammer | 52 / 50 | 27/52 = 51.9 % | 26/50 = 52.0 % | +2.4 (41) | 5 | 46 |

### By grasp family / affordance (which end of the tool faces the object)
| grasp family | valid (physical / frozen) | physical SR | frozen SR | paired Δ (pp, n pairs) | physical drops | slip events |
|---|---|---|---|---|---|---|
| A-handle · conventional tip | 103 / 106 | 56/103 = 54.4 % | 67/106 = 63.2 % | -6.7 (89) | 17 | 84 |
| A-head · unconventional tip | 86 / 88 | 48/86 = 55.8 % | 54/88 = 61.4 % | -6.1 (82) | 13 | 64 |
| T-handle · conventional end | 187 / 187 | 84/187 = 44.9 % | 100/187 = 53.5 % | -8.3 (168) | 33 | 150 |
| T-head · unconventional end | 82 / 80 | 39/82 = 47.6 % | 41/80 = 51.2 % | -5.3 (76) | 16 | 59 |
| T-mid · both ends | 125 / 128 | 61/125 = 48.8 % | 66/128 = 51.6 % | +0.9 (111) | 13 | 88 |

### By constraint type
| constraint | valid (physical / frozen) | physical SR | frozen SR | paired Δ (pp, n pairs) | physical drops | slip events |
|---|---|---|---|---|---|---|
| block | 77 / 77 | 34/77 = 44.2 % | 41/77 = 53.2 % | -7.5 (67) | 11 | 59 |
| channel | 63 / 64 | 30/63 = 47.6 % | 31/64 = 48.4 % | -1.8 (56) | 12 | 53 |
| corner | 68 / 65 | 30/68 = 44.1 % | 30/65 = 46.2 % | -4.9 (61) | 19 | 56 |
| gap | 71 / 72 | 41/71 = 57.7 % | 44/72 = 61.1 % | -3.1 (65) | 6 | 54 |
| none | 74 / 81 | 31/74 = 41.9 % | 51/81 = 63.0 % | -14.7 (68) | 9 | 50 |
| rail | 72 / 79 | 38/72 = 52.8 % | 49/79 = 62.0 % | -9.9 (71) | 11 | 55 |
| step | 79 / 71 | 44/79 = 55.7 % | 36/71 = 50.7 % | +1.5 (66) | 10 | 59 |
| wall | 79 / 80 | 40/79 = 50.6 % | 46/80 = 57.5 % | -1.4 (72) | 14 | 59 |

### By task family
| task family | valid (physical / frozen) | physical SR | frozen SR | paired Δ (pp, n pairs) | physical drops | slip events |
|---|---|---|---|---|---|---|
| reorientation | 235 / 238 | 96/235 = 40.9 % | 121/238 = 50.8 % | -8.4 (215) | 48 | 193 |
| repose | 173 / 177 | 39/173 = 22.5 % | 47/177 = 26.6 % | -1.9 (155) | 29 | 145 |
| reposition | 175 / 174 | 153/175 = 87.4 % | 160/174 = 92.0 % | -4.5 (156) | 15 | 107 |

### By object
| object | valid (physical / frozen) | physical SR | frozen SR | paired Δ (pp, n pairs) | physical drops | slip events |
|---|---|---|---|---|---|---|
| 003_cracker_box | 45 / 44 | 18/45 = 40.0 % | 21/44 = 47.7 % | -6.8 (44) | 7 | 40 |
| 008_pudding_box | 44 / 47 | 19/44 = 43.2 % | 20/47 = 42.6 % | +0.0 (41) | 9 | 34 |
| 036_wood_block | 45 / 38 | 29/45 = 64.4 % | 25/38 = 65.8 % | +5.3 (38) | 4 | 30 |
| 061_foam_brick | 33 / 36 | 15/33 = 45.5 % | 19/36 = 52.8 % | -6.9 (29) | 6 | 23 |
| 071_nine_hole_peg_test | 43 / 38 | 27/43 = 62.8 % | 25/38 = 65.8 % | -2.9 (35) | 7 | 32 |
| 073-a_lego_duplo | 39 / 37 | 19/39 = 48.7 % | 23/37 = 62.2 % | -12.5 (32) | 9 | 28 |
| 3D_Dollhouse_Swing | 35 / 38 | 15/35 = 42.9 % | 23/38 = 60.5 % | -14.3 (35) | 7 | 28 |
| BlackBlack_Nintendo_3DSX | 46 / 47 | 21/46 = 45.7 % | 27/47 = 57.4 % | -11.1 (45) | 6 | 40 |
| COAST_GUARD_BOAT | 35 / 35 | 19/35 = 54.3 % | 21/35 = 60.0 % | -3.1 (32) | 6 | 26 |
| Circo_Fish_Toothbrush_Ho | 36 / 37 | 17/36 = 47.2 % | 17/37 = 45.9 % | +0.0 (30) | 6 | 29 |
| Ecoforms_Plant_Container | 36 / 35 | 19/36 = 52.8 % | 22/35 = 62.9 % | -6.7 (30) | 6 | 26 |
| Great_Dinos_Triceratops_ | 28 / 36 | 13/28 = 46.4 % | 20/36 = 55.6 % | -7.4 (27) | 5 | 22 |
| Lego_Friends_Mia | 43 / 45 | 17/43 = 39.5 % | 20/45 = 44.4 % | -4.7 (43) | 7 | 32 |
| Schleich_African_Black_R | 36 / 35 | 20/36 = 55.6 % | 20/35 = 57.1 % | -3.3 (30) | 4 | 31 |
| Thomas_Friends_Woodan_Ra | 39 / 41 | 20/39 = 51.3 % | 25/41 = 61.0 % | -5.7 (35) | 3 | 24 |

## 5. Controls
_Not run yet._

