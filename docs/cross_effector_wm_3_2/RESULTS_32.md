# Phase 3.2 results — physically grasped tools at scale (17 tool categories, affordance-diverse grasps, 15 objects, 8 constraint types)

Updated 2026-11-08 11:04 CET. **Status: PLAY FINISHING; W32 training next.** Built by `scripts/v32/page32.py` from the records on disk (commit c026d95; grasp bank sha ba76751c1fe6; manifest sha 2d50ede3d1cd, 1176 trials per condition). Plan: `PLAN_32.md`; log: `RUN_LOG_32.md`.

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
Total 583,428 ticks.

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
| 038_padlock | 3 | 30,910 | 16 | 14 / 16 | 34 |
| 022_windex_bottle | 3 | 37,940 | 17 | 16 / 17 | 27 |
| 072-c_toy_airplane | 3 | 25,000 | 16 | 15 / 16 | 5 |
| 065-a_cups | 3 | 28,411 | 11 | 11 / 11 | 5 |

## 3. World model W32
_Not available yet._

## 4. Physical grasp vs frozen tool × seen / held-out grasp families (same W32 checkpoint, same MPC, same saved post-transport state)
Manipulation SR = task criterion (30° / 3 cm, 3 settled ticks) AND the tool retained (no drop) over valid trials; end-to-end counts acquisition failures and invalid starts as failures.

_Not available yet._

### Seen vs held-out grasp of the same tool on the same scene (physical)
_Not available yet._
### By tool

### By grasp family / affordance (which end of the tool faces the object)

### By constraint type

### By task family

### By object

## 5. Controls
_Not run yet._

