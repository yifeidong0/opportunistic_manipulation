# Phase 3.2 results — physically grasped tools at scale (17 tool categories, affordance-diverse grasps, 15 objects, 8 constraint types)

Updated 2026-11-08 12:03 CET. **Status: PARTIAL 12:05: matrix 101/1176 physical records.** Built by `scripts/v32/page32.py` from the records on disk (commit 683f59a; grasp bank sha ba76751c1fe6; manifest sha 2d50ede3d1cd, 1176 trials per condition). Plan: `PLAN_32.md`; log: `RUN_LOG_32.md`.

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
| physical · seen grasps (ID) | 54 | 6 | 11 | 21/37 = 56.8 % [40.9, 71.3] | 21/37 = 56.8 % | 26/54 = 48.1 % |
| physical · held-out grasp families (OOD) | 48 | 1 | 11 | 18/36 = 50.0 % [34.5, 65.5] | 18/36 = 50.0 % | 23/48 = 47.9 % |
| physical · all | 102 | 7 | 22 | 39/73 = 53.4 % [42.1, 64.4] | 39/73 = 53.4 % | 49/102 = 48.0 % |
| frozen · seen grasps (ID) | 51 | 6 | 8 | 22/37 = 59.5 % [43.5, 73.7] | 22/37 = 59.5 % | 27/51 = 52.9 % |
| frozen · held-out grasp families (OOD) | 46 | 1 | 9 | 21/36 = 58.3 % [42.2, 72.9] | 21/36 = 58.3 % | 25/46 = 54.3 % |
| frozen · all | 97 | 7 | 17 | 43/73 = 58.9 % [47.4, 69.5] | 43/73 = 58.9 % | 52/97 = 53.6 % |

| paired physical − frozen | pairs (both valid) | physical / frozen SR | Δ (pp) [paired bootstrap 95 %] | discordant (physical only / frozen only) | McNemar p |
|---|---|---|---|---|---|
| seen grasps | 34 | 58.8 / 61.8 | -2.9 [-11.8, +5.9] | 1 / 2 | 1.000 |
| held-out families | 32 | 53.1 / 59.4 | -6.2 [-21.9, +9.4] | 2 / 4 | 0.688 |
| all | 66 | 56.1 / 60.6 | -4.5 [-13.6, +4.5] | 3 / 6 | 0.508 |

### Seen vs held-out grasp of the same tool on the same scene (physical)
27 scenes with both grasps valid: seen 55.6 % vs held-out 48.1 %; Δ = +7.4 pp [-7.4, +22.2], discordant 3 / 1, McNemar p = 0.625.

### By tool
| tool | valid (physical / frozen) | physical SR | frozen SR | paired Δ (pp, n pairs) | physical drops | slip events |
|---|---|---|---|---|---|---|
| 030_fork | 53 / 54 | 25/53 = 47.2 % | 30/54 = 55.6 % | -8.2 (49) | 7 | 30 |
| 031_spoon | 20 / 19 | 14/20 = 70.0 % | 13/19 = 68.4 % | +5.9 (17) | 2 | 10 |

### By grasp family / affordance (which end of the tool faces the object)
| grasp family | valid (physical / frozen) | physical SR | frozen SR | paired Δ (pp, n pairs) | physical drops | slip events |
|---|---|---|---|---|---|---|
| A-handle · conventional tip | 19 / 18 | 13/19 = 68.4 % | 11/18 = 61.1 % | +5.6 (18) | 1 | 10 |
| T-handle · conventional end | 36 / 36 | 18/36 = 50.0 % | 21/36 = 58.3 % | -6.2 (32) | 5 | 18 |
| T-head · unconventional end | 11 / 10 | 5/11 = 45.5 % | 7/10 = 70.0 % | -20.0 (10) | 2 | 9 |
| T-mid · both ends | 7 / 9 | 3/7 = 42.9 % | 4/9 = 44.4 % | +0.0 (6) | 1 | 3 |

### By constraint type
| constraint | valid (physical / frozen) | physical SR | frozen SR | paired Δ (pp, n pairs) | physical drops | slip events |
|---|---|---|---|---|---|---|
| block | 10 / 10 | 2/10 = 20.0 % | 3/10 = 30.0 % | -11.1 (9) | 1 | 7 |
| channel | 8 / 8 | 3/8 = 37.5 % | 4/8 = 50.0 % | -14.3 (7) | 2 | 4 |
| corner | 8 / 8 | 6/8 = 75.0 % | 6/8 = 75.0 % | +0.0 (8) | 0 | 4 |
| gap | 10 / 9 | 6/10 = 60.0 % | 7/9 = 77.8 % | -11.1 (9) | 1 | 4 |
| none | 7 / 7 | 5/7 = 71.4 % | 6/7 = 85.7 % | +0.0 (6) | 1 | 3 |
| rail | 10 / 13 | 6/10 = 60.0 % | 8/13 = 61.5 % | -10.0 (10) | 0 | 6 |
| step | 9 / 10 | 5/9 = 55.6 % | 5/10 = 50.0 % | +11.1 (9) | 2 | 7 |
| wall | 11 / 8 | 6/11 = 54.5 % | 4/8 = 50.0 % | +0.0 (8) | 2 | 5 |

### By task family
| task family | valid (physical / frozen) | physical SR | frozen SR | paired Δ (pp, n pairs) | physical drops | slip events |
|---|---|---|---|---|---|---|
| reorientation | 30 / 32 | 10/30 = 33.3 % | 15/32 = 46.9 % | -13.8 (29) | 5 | 21 |
| repose | 19 / 15 | 6/19 = 31.6 % | 3/15 = 20.0 % | +7.7 (13) | 3 | 12 |
| reposition | 24 / 26 | 23/24 = 95.8 % | 25/26 = 96.2 % | +0.0 (24) | 1 | 7 |

### By object
| object | valid (physical / frozen) | physical SR | frozen SR | paired Δ (pp, n pairs) | physical drops | slip events |
|---|---|---|---|---|---|---|
| 003_cracker_box | 4 / 3 | 2/4 = 50.0 % | 2/3 = 66.7 % | +0.0 (3) | 1 | 2 |
| 008_pudding_box | 2 / 2 | 0/2 = 0.0 % | 0/2 = 0.0 % | +0.0 (2) | 0 | 2 |
| 036_wood_block | 7 / 6 | 6/7 = 85.7 % | 6/6 = 100.0 % | +0.0 (6) | 0 | 3 |
| 061_foam_brick | 5 / 6 | 4/5 = 80.0 % | 3/6 = 50.0 % | +20.0 (5) | 0 | 1 |
| 071_nine_hole_peg_test | 6 / 6 | 4/6 = 66.7 % | 3/6 = 50.0 % | +16.7 (6) | 0 | 3 |
| 073-a_lego_duplo | 2 / 2 | 2/2 = 100.0 % | 2/2 = 100.0 % | +0.0 (2) | 0 | 0 |
| 3D_Dollhouse_Swing | 8 / 8 | 2/8 = 25.0 % | 3/8 = 37.5 % | -12.5 (8) | 2 | 6 |
| BlackBlack_Nintendo_3DSX | 6 / 3 | 2/6 = 33.3 % | 2/3 = 66.7 % | -66.7 (3) | 1 | 4 |
| COAST_GUARD_BOAT | 4 / 4 | 2/4 = 50.0 % | 2/4 = 50.0 % | +0.0 (4) | 1 | 3 |
| Circo_Fish_Toothbrush_Ho | 3 / 5 | 1/3 = 33.3 % | 1/5 = 20.0 % | +0.0 (3) | 1 | 2 |
| Ecoforms_Plant_Container | 3 / 3 | 2/3 = 66.7 % | 3/3 = 100.0 % | -33.3 (3) | 1 | 3 |
| Great_Dinos_Triceratops_ | 4 / 6 | 2/4 = 50.0 % | 5/6 = 83.3 % | -33.3 (3) | 0 | 2 |
| Lego_Friends_Mia | 7 / 7 | 4/7 = 57.1 % | 5/7 = 71.4 % | -14.3 (7) | 1 | 3 |
| Schleich_African_Black_R | 4 / 4 | 1/4 = 25.0 % | 0/4 = 0.0 % | +25.0 (4) | 0 | 2 |
| Thomas_Friends_Woodan_Ra | 8 / 8 | 5/8 = 62.5 % | 6/8 = 75.0 % | +0.0 (7) | 1 | 4 |

## 5. Controls
_Not run yet._

