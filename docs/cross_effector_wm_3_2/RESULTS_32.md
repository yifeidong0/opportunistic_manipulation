# Phase 3.2 results — physically grasped tools at scale (17 tool categories, affordance-diverse grasps, 15 objects, 8 constraint types)

Updated 2026-11-08 17:02 CET. **Status: PARTIAL.** Built by `scripts/v32/page32.py` from the records on disk (commit 6f567dc; grasp bank sha ba76751c1fe6; manifest sha 2d50ede3d1cd, 1176 trials per condition). Plan: `PLAN_32.md`; log: `RUN_LOG_32.md`.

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
| physical · seen grasps (ID) | 574 | 32 | 144 | 193/398 = 48.5 % [43.6, 53.4] | 193/398 = 48.5 % | 281/574 = 49.0 % |
| physical · held-out grasp families (OOD) | 522 | 36 | 144 | 169/342 = 49.4 % [44.2, 54.7] | 169/342 = 49.4 % | 249/522 = 47.7 % |
| physical · all | 1096 | 68 | 288 | 362/740 = 48.9 % [45.3, 52.5] | 362/740 = 48.9 % | 530/1096 = 48.4 % |
| frozen · seen grasps (ID) | 567 | 32 | 146 | 204/389 = 52.4 % [47.5, 57.4] | 204/389 = 52.4 % | 292/567 = 51.5 % |
| frozen · held-out grasp families (OOD) | 520 | 36 | 132 | 200/352 = 56.8 % [51.6, 61.9] | 200/352 = 56.8 % | 285/520 = 54.8 % |
| frozen · all | 1087 | 68 | 278 | 404/741 = 54.5 % [50.9, 58.1] | 404/741 = 54.5 % | 577/1087 = 53.1 % |

| paired physical − frozen | pairs (both valid) | physical / frozen SR | Δ (pp) [paired bootstrap 95 %] | discordant (physical only / frozen only) | McNemar p |
|---|---|---|---|---|---|
| seen grasps | 353 | 47.6 / 51.0 | -3.4 [-7.6, +0.6] | 22 / 34 | 0.141 |
| held-out families | 310 | 49.7 / 56.1 | -6.5 [-11.3, -1.6] | 20 / 40 | 0.013 |
| all | 663 | 48.6 / 53.4 | -4.8 [-8.1, -1.7] | 42 / 74 | 0.004 |

### Seen vs held-out grasp of the same tool on the same scene (physical)
276 scenes with both grasps valid: seen 48.6 % vs held-out 48.2 %; Δ = +0.4 pp [-5.4, +6.2], discordant 33 / 32, McNemar p = 1.000.

### By tool
| tool | valid (physical / frozen) | physical SR | frozen SR | paired Δ (pp, n pairs) | physical drops | slip events |
|---|---|---|---|---|---|---|
| 006_mustard_bottle | 42 / 49 | 18/42 = 42.9 % | 27/49 = 55.1 % | -13.2 (38) | 15 | 37 |
| 022_windex_bottle | 24 / 20 | 9/24 = 37.5 % | 7/20 = 35.0 % | -5.3 (19) | 1 | 24 |
| 025_mug | 48 / 50 | 19/48 = 39.6 % | 21/50 = 42.0 % | -2.3 (44) | 15 | 45 |
| 030_fork | 54 / 57 | 24/54 = 44.4 % | 30/57 = 52.6 % | -9.6 (52) | 6 | 32 |
| 031_spoon | 52 / 53 | 28/52 = 53.8 % | 29/53 = 54.7 % | +6.2 (48) | 6 | 33 |
| 032_knife | 51 / 51 | 25/51 = 49.0 % | 26/51 = 51.0 % | +2.1 (47) | 8 | 40 |
| 033_spatula | 50 / 44 | 23/50 = 46.0 % | 24/44 = 54.5 % | -9.8 (41) | 3 | 47 |
| 035_power_drill | 26 / 32 | 12/26 = 46.2 % | 20/32 = 62.5 % | -20.0 (25) | 10 | 24 |
| 037_scissors | 50 / 48 | 30/50 = 60.0 % | 24/48 = 50.0 % | +13.6 (44) | 1 | 32 |
| 038_padlock | 53 / 53 | 30/53 = 56.6 % | 32/53 = 60.4 % | -2.1 (48) | 4 | 33 |
| 040_large_marker | 34 / 35 | 14/34 = 41.2 % | 17/35 = 48.6 % | -12.9 (31) | 12 | 24 |
| 042_adjustable_wrench | 51 / 55 | 21/51 = 41.2 % | 34/55 = 61.8 % | -18.0 (50) | 12 | 43 |
| 043_phillips_screwdriver | 58 / 54 | 30/58 = 51.7 % | 32/54 = 59.3 % | -7.7 (52) | 9 | 42 |
| 044_flat_screwdriver | 53 / 55 | 28/53 = 52.8 % | 32/55 = 58.2 % | -7.8 (51) | 2 | 38 |
| 048_hammer | 52 / 50 | 27/52 = 51.9 % | 26/50 = 52.0 % | +2.4 (41) | 5 | 46 |
| 065-a_cups | 6 / 5 | 3/6 = 50.0 % | 5/5 = 100.0 % | -25.0 (4) | 1 | 2 |
| 072-c_toy_airplane | 36 / 30 | 21/36 = 58.3 % | 18/30 = 60.0 % | +3.6 (28) | 2 | 24 |

### By grasp family / affordance (which end of the tool faces the object)
| grasp family | valid (physical / frozen) | physical SR | frozen SR | paired Δ (pp, n pairs) | physical drops | slip events |
|---|---|---|---|---|---|---|
| A-handle · conventional tip | 131 / 138 | 69/131 = 52.7 % | 84/138 = 60.9 % | -8.6 (116) | 18 | 109 |
| A-head · unconventional tip | 86 / 88 | 48/86 = 55.8 % | 54/88 = 61.4 % | -6.1 (82) | 13 | 64 |
| T-handle · conventional end | 256 / 252 | 110/256 = 43.0 % | 129/252 = 51.2 % | -7.5 (227) | 47 | 207 |
| T-head · unconventional end | 102 / 98 | 51/102 = 50.0 % | 49/98 = 50.0 % | -2.1 (94) | 18 | 72 |
| T-mid · both ends | 165 / 165 | 84/165 = 50.9 % | 88/165 = 53.3 % | +1.4 (144) | 16 | 114 |

### By constraint type
| constraint | valid (physical / frozen) | physical SR | frozen SR | paired Δ (pp, n pairs) | physical drops | slip events |
|---|---|---|---|---|---|---|
| block | 99 / 98 | 45/99 = 45.5 % | 54/98 = 55.1 % | -7.1 (85) | 15 | 77 |
| channel | 80 / 82 | 36/80 = 45.0 % | 44/82 = 53.7 % | -8.3 (72) | 13 | 68 |
| corner | 87 / 86 | 38/87 = 43.7 % | 39/86 = 45.3 % | -5.1 (79) | 25 | 73 |
| gap | 92 / 90 | 54/92 = 58.7 % | 53/90 = 58.9 % | -2.4 (82) | 7 | 70 |
| none | 92 / 100 | 38/92 = 41.3 % | 60/100 = 60.0 % | -11.9 (84) | 11 | 63 |
| rail | 93 / 96 | 48/93 = 51.6 % | 54/96 = 56.2 % | -5.7 (87) | 12 | 71 |
| step | 97 / 88 | 52/97 = 53.6 % | 44/88 = 50.0 % | +1.2 (82) | 12 | 70 |
| wall | 100 / 101 | 51/100 = 51.0 % | 56/101 = 55.4 % | +0.0 (92) | 17 | 74 |

### By task family
| task family | valid (physical / frozen) | physical SR | frozen SR | paired Δ (pp, n pairs) | physical drops | slip events |
|---|---|---|---|---|---|---|
| reorientation | 299 / 303 | 127/299 = 42.5 % | 156/303 = 51.5 % | -8.1 (273) | 55 | 245 |
| repose | 228 / 228 | 51/228 = 22.4 % | 55/228 = 24.1 % | +0.0 (203) | 38 | 193 |
| reposition | 213 / 210 | 184/213 = 86.4 % | 193/210 = 91.9 % | -5.3 (187) | 19 | 128 |

### By object
| object | valid (physical / frozen) | physical SR | frozen SR | paired Δ (pp, n pairs) | physical drops | slip events |
|---|---|---|---|---|---|---|
| 003_cracker_box | 56 / 56 | 24/56 = 42.9 % | 29/56 = 51.8 % | -7.3 (55) | 9 | 48 |
| 008_pudding_box | 52 / 57 | 21/52 = 40.4 % | 21/57 = 36.8 % | +2.0 (50) | 9 | 42 |
| 036_wood_block | 54 / 46 | 37/54 = 68.5 % | 31/46 = 67.4 % | +6.5 (46) | 5 | 37 |
| 061_foam_brick | 42 / 42 | 20/42 = 47.6 % | 22/42 = 52.4 % | -5.9 (34) | 7 | 31 |
| 071_nine_hole_peg_test | 56 / 52 | 33/56 = 58.9 % | 31/52 = 59.6 % | +0.0 (48) | 9 | 39 |
| 073-a_lego_duplo | 46 / 45 | 22/46 = 47.8 % | 28/45 = 62.2 % | -10.5 (38) | 10 | 34 |
| 3D_Dollhouse_Swing | 46 / 48 | 20/46 = 43.5 % | 28/48 = 58.3 % | -9.3 (43) | 8 | 35 |
| BlackBlack_Nintendo_3DSX | 58 / 59 | 27/58 = 46.6 % | 31/59 = 52.5 % | -5.3 (57) | 8 | 50 |
| COAST_GUARD_BOAT | 43 / 42 | 21/43 = 48.8 % | 25/42 = 59.5 % | -7.7 (39) | 8 | 30 |
| Circo_Fish_Toothbrush_Ho | 47 / 48 | 19/47 = 40.4 % | 22/48 = 45.8 % | -7.3 (41) | 7 | 39 |
| Ecoforms_Plant_Container | 49 / 46 | 25/49 = 51.0 % | 29/46 = 63.0 % | -12.2 (41) | 8 | 34 |
| Great_Dinos_Triceratops_ | 38 / 48 | 19/38 = 50.0 % | 27/48 = 56.2 % | -5.6 (36) | 7 | 30 |
| Lego_Friends_Mia | 57 / 56 | 23/57 = 40.4 % | 25/56 = 44.6 % | -3.8 (53) | 9 | 44 |
| Schleich_African_Black_R | 43 / 41 | 24/43 = 55.8 % | 23/41 = 56.1 % | -5.9 (34) | 4 | 37 |
| Thomas_Friends_Woodan_Ra | 53 / 55 | 27/53 = 50.9 % | 32/55 = 58.2 % | -4.2 (48) | 4 | 36 |

## 5. Controls
_Not run yet._

