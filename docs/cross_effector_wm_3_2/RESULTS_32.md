# Phase 3.2 results — physically grasped tools at scale (17 tool categories, affordance-diverse grasps, 15 objects, 8 constraint types)

Updated 2026-11-08 12:59 CET. **Status: PARTIAL 13:00: matrix 208/1176 physical records (nest removed in every counted record).** Built by `scripts/v32/page32.py` from the records on disk (commit 59160c0; grasp bank sha ba76751c1fe6; manifest sha 2d50ede3d1cd, 1176 trials per condition). Plan: `PLAN_32.md`; log: `RUN_LOG_32.md`.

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
| physical · seen grasps (ID) | 107 | 5 | 26 | 36/76 = 47.4 % [36.5, 58.4] | 36/76 = 47.4 % | 57/107 = 53.3 % |
| physical · held-out grasp families (OOD) | 101 | 11 | 17 | 39/73 = 53.4 % [42.1, 64.4] | 39/73 = 53.4 % | 51/101 = 50.5 % |
| physical · all | 208 | 16 | 43 | 75/149 = 50.3 % [42.4, 58.3] | 75/149 = 50.3 % | 108/208 = 51.9 % |
| frozen · seen grasps (ID) | 99 | 5 | 28 | 36/66 = 54.5 % [42.6, 66.0] | 36/66 = 54.5 % | 52/99 = 52.5 % |
| frozen · held-out grasp families (OOD) | 97 | 11 | 19 | 39/67 = 58.2 % [46.3, 69.3] | 39/67 = 58.2 % | 52/97 = 53.6 % |
| frozen · all | 196 | 16 | 47 | 75/133 = 56.4 % [47.9, 64.5] | 75/133 = 56.4 % | 104/196 = 53.1 % |

| paired physical − frozen | pairs (both valid) | physical / frozen SR | Δ (pp) [paired bootstrap 95 %] | discordant (physical only / frozen only) | McNemar p |
|---|---|---|---|---|---|
| seen grasps | 61 | 50.8 / 50.8 | +0.0 [-8.2, +8.2] | 3 / 3 | 1.000 |
| held-out families | 64 | 56.2 / 57.8 | -1.6 [-12.5, +7.8] | 5 / 6 | 1.000 |
| all | 125 | 53.6 / 54.4 | -0.8 [-7.2, +5.6] | 8 / 9 | 1.000 |

### Seen vs held-out grasp of the same tool on the same scene (physical)
57 scenes with both grasps valid: seen 49.1 % vs held-out 50.9 %; Δ = -1.8 pp [-12.3, +10.5], discordant 5 / 6, McNemar p = 1.000.

### By tool
| tool | valid (physical / frozen) | physical SR | frozen SR | paired Δ (pp, n pairs) | physical drops | slip events |
|---|---|---|---|---|---|---|
| 030_fork | 21 / 16 | 13/21 = 61.9 % | 12/16 = 75.0 % | +0.0 (16) | 1 | 12 |
| 031_spoon | 26 / 26 | 13/26 = 50.0 % | 14/26 = 53.8 % | +4.2 (24) | 4 | 17 |
| 032_knife | 51 / 51 | 25/51 = 49.0 % | 26/51 = 51.0 % | +2.1 (47) | 8 | 40 |
| 033_spatula | 50 / 40 | 23/50 = 46.0 % | 23/40 = 57.5 % | -7.9 (38) | 3 | 47 |
| 035_power_drill | 1 / 0 | 1/1 = 100.0 % | 0/0 = 0.0 % | +0.0 (0) | 0 | 1 |

### By grasp family / affordance (which end of the tool faces the object)
| grasp family | valid (physical / frozen) | physical SR | frozen SR | paired Δ (pp, n pairs) | physical drops | slip events |
|---|---|---|---|---|---|---|
| A-handle · conventional tip | 10 / 9 | 7/10 = 70.0 % | 7/9 = 77.8 % | +0.0 (9) | 0 | 5 |
| A-head · unconventional tip | 26 / 26 | 12/26 = 46.2 % | 14/26 = 53.8 % | -4.2 (24) | 6 | 24 |
| T-handle · conventional end | 60 / 52 | 28/60 = 46.7 % | 28/52 = 53.8 % | -6.0 (50) | 6 | 50 |
| T-head · unconventional end | 12 / 10 | 6/12 = 50.0 % | 5/10 = 50.0 % | +10.0 (10) | 1 | 9 |
| T-mid · both ends | 41 / 36 | 22/41 = 53.7 % | 21/36 = 58.3 % | +6.2 (32) | 3 | 29 |

### By constraint type
| constraint | valid (physical / frozen) | physical SR | frozen SR | paired Δ (pp, n pairs) | physical drops | slip events |
|---|---|---|---|---|---|---|
| block | 19 / 16 | 5/19 = 26.3 % | 7/16 = 43.8 % | -13.3 (15) | 2 | 16 |
| channel | 16 / 15 | 6/16 = 37.5 % | 7/15 = 46.7 % | -6.7 (15) | 3 | 13 |
| corner | 17 / 15 | 6/17 = 35.3 % | 7/15 = 46.7 % | -6.7 (15) | 7 | 16 |
| gap | 21 / 19 | 14/21 = 66.7 % | 12/19 = 63.2 % | +5.6 (18) | 1 | 17 |
| none | 18 / 20 | 9/18 = 50.0 % | 12/20 = 60.0 % | -6.2 (16) | 0 | 12 |
| rail | 14 / 12 | 9/14 = 64.3 % | 7/12 = 58.3 % | +8.3 (12) | 1 | 10 |
| step | 23 / 20 | 13/23 = 56.5 % | 10/20 = 50.0 % | +5.0 (20) | 1 | 18 |
| wall | 21 / 16 | 13/21 = 61.9 % | 13/16 = 81.2 % | +7.1 (14) | 1 | 15 |

### By task family
| task family | valid (physical / frozen) | physical SR | frozen SR | paired Δ (pp, n pairs) | physical drops | slip events |
|---|---|---|---|---|---|---|
| reorientation | 60 / 54 | 24/60 = 40.0 % | 30/54 = 55.6 % | -8.0 (50) | 10 | 50 |
| repose | 46 / 40 | 9/46 = 19.6 % | 7/40 = 17.5 % | +7.9 (38) | 6 | 38 |
| reposition | 43 / 39 | 42/43 = 97.7 % | 38/39 = 97.4 % | +0.0 (37) | 0 | 29 |

### By object
| object | valid (physical / frozen) | physical SR | frozen SR | paired Δ (pp, n pairs) | physical drops | slip events |
|---|---|---|---|---|---|---|
| 003_cracker_box | 16 / 13 | 6/16 = 37.5 % | 6/13 = 46.2 % | -7.7 (13) | 3 | 13 |
| 008_pudding_box | 14 / 13 | 6/14 = 42.9 % | 5/13 = 38.5 % | +0.0 (13) | 2 | 9 |
| 036_wood_block | 12 / 9 | 8/12 = 66.7 % | 6/9 = 66.7 % | +11.1 (9) | 0 | 9 |
| 061_foam_brick | 7 / 8 | 5/7 = 71.4 % | 5/8 = 62.5 % | +33.3 (6) | 0 | 4 |
| 071_nine_hole_peg_test | 10 / 7 | 5/10 = 50.0 % | 5/7 = 71.4 % | -14.3 (7) | 2 | 7 |
| 073-a_lego_duplo | 13 / 11 | 6/13 = 46.2 % | 9/11 = 81.8 % | -20.0 (10) | 2 | 8 |
| 3D_Dollhouse_Swing | 7 / 7 | 5/7 = 71.4 % | 5/7 = 71.4 % | +0.0 (7) | 0 | 6 |
| BlackBlack_Nintendo_3DSX | 9 / 9 | 4/9 = 44.4 % | 4/9 = 44.4 % | +0.0 (9) | 2 | 7 |
| COAST_GUARD_BOAT | 12 / 10 | 8/12 = 66.7 % | 8/10 = 80.0 % | +0.0 (10) | 1 | 9 |
| Circo_Fish_Toothbrush_Ho | 5 / 5 | 2/5 = 40.0 % | 3/5 = 60.0 % | +0.0 (4) | 1 | 5 |
| Ecoforms_Plant_Container | 7 / 7 | 5/7 = 71.4 % | 5/7 = 71.4 % | +0.0 (6) | 1 | 7 |
| Great_Dinos_Triceratops_ | 5 / 6 | 3/5 = 60.0 % | 4/6 = 66.7 % | +0.0 (5) | 0 | 5 |
| Lego_Friends_Mia | 13 / 13 | 5/13 = 38.5 % | 6/13 = 46.2 % | -8.3 (12) | 2 | 11 |
| Schleich_African_Black_R | 10 / 9 | 5/10 = 50.0 % | 3/9 = 33.3 % | +12.5 (8) | 0 | 10 |
| Thomas_Friends_Woodan_Ra | 9 / 6 | 2/9 = 22.2 % | 1/6 = 16.7 % | +0.0 (6) | 0 | 7 |

## 5. Controls
_Not run yet._

