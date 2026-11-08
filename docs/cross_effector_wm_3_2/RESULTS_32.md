# Phase 3.2 results — physically grasped tools at scale (17 tool categories, affordance-diverse grasps, 15 objects, 8 constraint types)

Updated 2026-11-08 19:30 CET. **Status: PARTIAL.** Built by `scripts/v32/page32.py` from the records on disk (commit 22f3742; grasp bank sha ba76751c1fe6; manifest sha 2d50ede3d1cd, 1176 trials per condition). Plan: `PLAN_32.md`; log: `RUN_LOG_32.md`.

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
| physical · seen grasps (ID) | 612 | 32 | 157 | 209/423 = 49.4 % [44.7, 54.2] | 209/423 = 49.4 % | 305/612 = 49.8 % |
| physical · held-out grasp families (OOD) | 564 | 38 | 154 | 180/372 = 48.4 % [43.4, 53.5] | 180/372 = 48.4 % | 266/564 = 47.2 % |
| physical · all | 1176 | 70 | 311 | 389/795 = 48.9 % [45.5, 52.4] | 389/795 = 48.9 % | 571/1176 = 48.6 % |
| frozen · seen grasps (ID) | 612 | 32 | 163 | 215/417 = 51.6 % [46.8, 56.3] | 215/417 = 51.6 % | 313/612 = 51.1 % |
| frozen · held-out grasp families (OOD) | 564 | 38 | 144 | 217/382 = 56.8 % [51.8, 61.7] | 217/382 = 56.8 % | 310/564 = 55.0 % |
| frozen · all | 1176 | 70 | 307 | 432/799 = 54.1 % [50.6, 57.5] | 432/799 = 54.1 % | 623/1176 = 53.0 % |

| paired physical − frozen | pairs (both valid) | physical / frozen SR | Δ (pp) [paired bootstrap 95 %] | discordant (physical only / frozen only) | McNemar p |
|---|---|---|---|---|---|
| seen grasps | 379 | 47.8 / 49.9 | -2.1 [-6.3, +2.1] | 29 / 37 | 0.389 |
| held-out families | 337 | 48.7 / 56.1 | -7.4 [-12.2, -2.7] | 21 / 46 | 0.003 |
| all | 716 | 48.2 / 52.8 | -4.6 [-7.8, -1.5] | 50 / 83 | 0.005 |

### Seen vs held-out grasp of the same tool on the same scene (physical)
304 scenes with both grasps valid: seen 49.0 % vs held-out 47.0 %; Δ = +2.0 pp [-3.6, +7.6], discordant 40 / 34, McNemar p = 0.561.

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
| 065-a_cups | 51 / 48 | 24/51 = 47.1 % | 26/48 = 54.2 % | -4.7 (43) | 8 | 37 |
| 072-c_toy_airplane | 46 / 45 | 27/46 = 58.7 % | 25/45 = 55.6 % | +2.4 (42) | 2 | 32 |

### By grasp family / affordance (which end of the tool faces the object)
| grasp family | valid (physical / frozen) | physical SR | frozen SR | paired Δ (pp, n pairs) | physical drops | slip events |
|---|---|---|---|---|---|---|
| A-handle · conventional tip | 134 / 140 | 71/134 = 53.0 % | 86/140 = 61.4 % | -9.3 (118) | 18 | 112 |
| A-head · unconventional tip | 92 / 95 | 52/92 = 56.5 % | 57/95 = 60.0 % | -3.4 (87) | 13 | 69 |
| T-handle · conventional end | 267 / 266 | 114/267 = 42.7 % | 135/266 = 50.8 % | -7.5 (240) | 48 | 215 |
| T-head · unconventional end | 127 / 122 | 60/127 = 47.2 % | 63/122 = 51.6 % | -5.2 (116) | 23 | 90 |
| T-mid · both ends | 175 / 176 | 92/175 = 52.6 % | 91/176 = 51.7 % | +3.2 (155) | 17 | 123 |

### By constraint type
| constraint | valid (physical / frozen) | physical SR | frozen SR | paired Δ (pp, n pairs) | physical drops | slip events |
|---|---|---|---|---|---|---|
| block | 107 / 107 | 47/107 = 43.9 % | 58/107 = 54.2 % | -7.5 (93) | 15 | 84 |
| channel | 87 / 87 | 42/87 = 48.3 % | 47/87 = 54.0 % | -7.8 (77) | 13 | 74 |
| corner | 94 / 95 | 41/94 = 43.6 % | 44/95 = 46.3 % | -5.7 (87) | 27 | 79 |
| gap | 97 / 96 | 57/97 = 58.8 % | 56/96 = 58.3 % | -2.3 (87) | 8 | 75 |
| none | 98 / 106 | 39/98 = 39.8 % | 61/106 = 57.5 % | -11.1 (90) | 11 | 67 |
| rail | 98 / 100 | 50/98 = 51.0 % | 56/100 = 56.0 % | -5.5 (91) | 14 | 74 |
| step | 105 / 97 | 58/105 = 55.2 % | 50/97 = 51.5 % | +1.1 (90) | 12 | 74 |
| wall | 109 / 111 | 55/109 = 50.5 % | 60/111 = 54.1 % | +1.0 (101) | 19 | 82 |

### By task family
| task family | valid (physical / frozen) | physical SR | frozen SR | paired Δ (pp, n pairs) | physical drops | slip events |
|---|---|---|---|---|---|---|
| reorientation | 313 / 322 | 132/313 = 42.2 % | 163/322 = 50.6 % | -8.0 (288) | 58 | 257 |
| repose | 253 / 252 | 59/253 = 23.3 % | 64/252 = 25.4 % | -0.4 (227) | 40 | 215 |
| reposition | 229 / 225 | 198/229 = 86.5 % | 205/225 = 91.1 % | -4.5 (201) | 21 | 137 |

### By object
| object | valid (physical / frozen) | physical SR | frozen SR | paired Δ (pp, n pairs) | physical drops | slip events |
|---|---|---|---|---|---|---|
| 003_cracker_box | 58 / 58 | 24/58 = 41.4 % | 29/58 = 50.0 % | -7.0 (57) | 10 | 50 |
| 008_pudding_box | 55 / 59 | 21/55 = 38.2 % | 21/59 = 35.6 % | +1.9 (52) | 10 | 45 |
| 036_wood_block | 59 / 52 | 41/59 = 69.5 % | 35/52 = 67.3 % | +7.8 (51) | 5 | 38 |
| 061_foam_brick | 46 / 47 | 22/46 = 47.8 % | 25/47 = 53.2 % | -5.3 (38) | 7 | 34 |
| 071_nine_hole_peg_test | 58 / 54 | 35/58 = 60.3 % | 32/54 = 59.3 % | +2.0 (50) | 9 | 40 |
| 073-a_lego_duplo | 50 / 48 | 24/50 = 48.0 % | 31/48 = 64.6 % | -14.6 (41) | 11 | 38 |
| 3D_Dollhouse_Swing | 48 / 52 | 21/48 = 43.8 % | 29/52 = 55.8 % | -8.5 (47) | 9 | 37 |
| BlackBlack_Nintendo_3DSX | 65 / 65 | 30/65 = 46.2 % | 36/65 = 55.4 % | -7.9 (63) | 9 | 56 |
| COAST_GUARD_BOAT | 46 / 46 | 23/46 = 50.0 % | 27/46 = 58.7 % | -9.8 (41) | 8 | 33 |
| Circo_Fish_Toothbrush_Ho | 51 / 51 | 19/51 = 37.3 % | 22/51 = 43.1 % | -6.8 (44) | 8 | 42 |
| Ecoforms_Plant_Container | 51 / 48 | 25/51 = 49.0 % | 29/48 = 60.4 % | -11.6 (43) | 9 | 36 |
| Great_Dinos_Triceratops_ | 41 / 50 | 22/41 = 53.7 % | 28/50 = 56.0 % | -2.6 (38) | 7 | 33 |
| Lego_Friends_Mia | 60 / 60 | 25/60 = 41.7 % | 27/60 = 45.0 % | -3.5 (57) | 9 | 46 |
| Schleich_African_Black_R | 48 / 46 | 26/48 = 54.2 % | 25/46 = 54.3 % | -7.7 (39) | 4 | 42 |
| Thomas_Friends_Woodan_Ra | 59 / 63 | 31/59 = 52.5 % | 36/63 = 57.1 % | +0.0 (55) | 4 | 39 |

## 5. Controls
| controller (physical, pre-registered quarter) | valid | SR | paired Δ W32 − control (pp, n) |
|---|---|---|---|
| w32_random | 245 | 96/245 = 39.2 % | +30.4 (214) |
| w32_frozenrel | 248 | 171/248 = 69.0 % | -1.3 (233) |

