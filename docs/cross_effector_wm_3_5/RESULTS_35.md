# Phase 3.5 results

Generated 2026-11-10 13:40 CET by `scripts/v35/analyze35.py` from immutable records under `results/phase_3_5/`. Counts with denominators; paired exact McNemar tests; Wilson 95 % intervals. Pending work is marked.

## 1. Broad core (Phase 2.10b suite, 1,039 trials, rigid attachment)

| controller | success | 95 % CI | status | invalid starts | mount drift > 2 mm/2° | end reasons |
|---|---|---|---|---|---|---|
| a1f | 309/561 = 55.1 % | [50.9, 59.1] | 478 pending | 73 | 302 | [(None, 466), ('cube_lost', 53), ('tcp_out_of_workspace', 41), ('unsafe_force', 1)] |


**a1f by stratum / fixture** (n so far):

| stratum | success |
|---|---|
| reorientation/face | 22/90 = 24.4 % |
| reorientation/yaw | 70/91 = 76.9 % |
| repose/face | 5/80 = 6.2 % |
| repose/yaw | 35/101 = 34.7 % |
| reposition/None | 177/199 = 88.9 % |

| fixture | success |
|---|---|
| block | 44/79 = 55.7 % |
| none | 101/175 = 57.7 % |
| rail | 17/34 = 50.0 % |
| step | 72/117 = 61.5 % |
| wall | 75/156 = 48.1 % |


| tool (historical assignment) | success |
|---|---|
| 004_sugar_box | 18/25 = 72.0 % |
| 005_tomato_soup_can | 2/20 = 10.0 % |
| 007_tuna_fish_can | 10/19 = 52.6 % |
| 011_banana | 9/18 = 50.0 % |
| 013_apple | 6/13 = 46.2 % |
| 026_sponge | 11/20 = 55.0 % |
| 030_fork | 12/23 = 52.2 % |
| 031_spoon | 7/11 = 63.6 % |
| 032_knife | 40/63 = 63.5 % |
| 037_scissors | 35/62 = 56.5 % |
| 040_large_marker | 12/22 = 54.5 % |
| 042_adjustable_wrench | 12/19 = 63.2 % |
| 043_phillips_screwdriver | 6/19 = 31.6 % |
| 044_flat_screwdriver | 7/11 = 63.6 % |
| 050_medium_clamp | 13/20 = 65.0 % |
| 051_large_clamp | 30/54 = 55.6 % |
| 055_baseball | 26/47 = 55.3 % |
| 056_tennis_ball | 12/18 = 66.7 % |
| 065-a_cups | 11/18 = 61.1 % |
| 072-b_toy_airplane | 30/59 = 50.8 % |


**a1f face-change failure taxonomy** (143 failed of 170 face trials so far):
| bucket | count |
|---|---|
| no tip (< 20 deg) | 36 |
| partial tilt 20-60 deg | 23 |
| object lost | 21 |
| tipped, wrong face / not settled | 20 |
| tcp_out_of_workspace | 18 |
| invalid start | 14 |
| tipped and fell back | 7 |
| no contact | 3 |
| unsafe_force | 1 |


## 2. Smoke matrix (6 tools × 4 grasps × 6 development objects × {none, fixture} = 288 cells; development-exposed scenes)

| controller | success | 95 % CI | status | init collisions |
|---|---|---|---|---|
| a1f | 175/288 = 60.8 % | [55.0, 66.2] | 0 pending | 1 |
| t35d | 105/191 = 55.0 % | [47.9, 61.9] | 97 pending | 1 |
| t35f | 15/24 = 62.5 % | [42.7, 78.8] | 264 pending | 0 |
| t35fm | 0/2 = 0.0 % | [0.0, 65.8] | 286 pending | 0 |
| t35m | 1/8 = 12.5 % | [2.2, 47.1] | 280 pending | 0 |


**Paired t35d vs a1f (smoke, 191 common cells):** t35d 105/191 = 55.0 % vs a1f 114/191 = 59.7 %; Δ -4.7 pp; discordant 3/12; p = 0.035.

| by | level | t35d | a1f | Δ pp |
|---|---|---|---|---|
| stratum | reorientation/face | 13/36 = 36.1 % | 17/36 = 47.2 % | -11.1 |
| stratum | reorientation/yaw | 17/27 = 63.0 % | 17/27 = 63.0 % | +0.0 |
| stratum | repose/face | 5/17 = 29.4 % | 10/17 = 58.8 % | -29.4 |
| stratum | repose/yaw | 6/39 = 15.4 % | 6/39 = 15.4 % | +0.0 |
| stratum | reposition/None | 64/72 = 88.9 % | 64/72 = 88.9 % | +0.0 |
| fixture | block | 11/16 = 68.8 % | 12/16 = 75.0 % | -6.2 |
| fixture | none | 57/98 = 58.2 % | 60/98 = 61.2 % | -3.1 |
| fixture | rail | 2/5 = 40.0 % | 2/5 = 40.0 % | +0.0 |
| fixture | step | 17/34 = 50.0 % | 18/34 = 52.9 % | -2.9 |
| fixture | wall | 18/38 = 47.4 % | 22/38 = 57.9 % | -10.5 |
| tool | 030_fork | 16/33 = 48.5 % | 19/33 = 57.6 % | -9.1 |
| tool | 031_spoon | 21/31 = 67.7 % | 23/31 = 74.2 % | -6.5 |
| tool | 033_spatula | 19/32 = 59.4 % | 21/32 = 65.6 % | -6.2 |
| tool | 042_adjustable_wrench | 17/31 = 54.8 % | 16/31 = 51.6 % | +3.2 |
| tool | 043_phillips_screwdriver | 14/30 = 46.7 % | 17/30 = 56.7 % | -10.0 |
| tool | 048_hammer | 18/34 = 52.9 % | 18/34 = 52.9 % | +0.0 |
| grasp family | A-handle | 21/32 = 65.6 % | 23/32 = 71.9 % | -6.2 |
| grasp family | T-handle | 32/63 = 50.8 % | 32/63 = 50.8 % | +0.0 |
| grasp family | T-head | 20/40 = 50.0 % | 24/40 = 60.0 % | -10.0 |
| grasp family | T-mid | 32/56 = 57.1 % | 35/56 = 62.5 % | -5.4 |
| object | 008_pudding_box | 21/32 = 65.6 % | 23/32 = 71.9 % | -6.2 |
| object | BUNNY_RATTLE | 16/32 = 50.0 % | 18/32 = 56.2 % | -6.2 |
| object | Ecoforms_Plant_Con | 20/34 = 58.8 % | 19/34 = 55.9 % | +2.9 |
| object | Epson_DURABrite_Ul | 20/30 = 66.7 % | 25/30 = 83.3 % | -16.7 |
| object | Markings_Letter_Ho | 12/35 = 34.3 % | 13/35 = 37.1 % | -2.9 |
| object | Wooden_ABC_123_Blo | 16/28 = 57.1 % | 16/28 = 57.1 % | +0.0 |


**t35d skill mechanism (cells where the skill was attempted: 93 of 191; face cells 53):** complete support→rotate→release sequences 18; settled face changes 13; blocker available 6; pivot kinds {'table_edge': 91, 'fixture': 2}; termination reasons {'contact_lost_unrecovered': 17, 'none': 16, 'unreachable_prepose': 16, 'face_changed': 13, 'rotate_timeout': 12, 'no_tool_contact': 10, 'stalled_unrecovered': 5, 'navigate_failed': 4}.


**Paired t35f vs a1f (smoke, 24 common cells):** t35f 15/24 = 62.5 % vs a1f 17/24 = 70.8 %; Δ -8.3 pp; discordant 0/2; p = 0.500.

| by | level | t35f | a1f | Δ pp |
|---|---|---|---|---|
| stratum | reorientation/face | 9/13 = 69.2 % | 10/13 = 76.9 % | -7.7 |
| stratum | repose/face | 6/11 = 54.5 % | 7/11 = 63.6 % | -9.1 |
| fixture | block | 3/3 = 100.0 % | 3/3 = 100.0 % | +0.0 |
| fixture | none | 6/12 = 50.0 % | 7/12 = 58.3 % | -8.3 |
| fixture | step | 2/3 = 66.7 % | 2/3 = 66.7 % | +0.0 |
| fixture | wall | 4/6 = 66.7 % | 5/6 = 83.3 % | -16.7 |
| tool | 043_phillips_screwdriver | 15/24 = 62.5 % | 17/24 = 70.8 % | -8.3 |
| grasp family | A-handle | 6/10 = 60.0 % | 8/10 = 80.0 % | -20.0 |
| grasp family | T-handle | 6/10 = 60.0 % | 6/10 = 60.0 % | +0.0 |
| grasp family | T-head | 3/4 = 75.0 % | 3/4 = 75.0 % | +0.0 |
| object | 008_pudding_box | 1/2 = 50.0 % | 1/2 = 50.0 % | +0.0 |
| object | BUNNY_RATTLE | 2/2 = 100.0 % | 2/2 = 100.0 % | +0.0 |
| object | Ecoforms_Plant_Con | 2/4 = 50.0 % | 3/4 = 75.0 % | -25.0 |
| object | Epson_DURABrite_Ul | 5/6 = 83.3 % | 6/6 = 100.0 % | -16.7 |
| object | Markings_Letter_Ho | 1/5 = 20.0 % | 1/5 = 20.0 % | +0.0 |
| object | Wooden_ABC_123_Blo | 4/5 = 80.0 % | 4/5 = 80.0 % | +0.0 |


**t35f skill mechanism (cells where the skill was attempted: 7 of 24; face cells 24):** complete support→rotate→release sequences 0; settled face changes 0; blocker available 1; pivot kinds {'table_edge': 7}; termination reasons {'rotate_timeout': 2, 'none': 2, 'unreachable_prepose': 1, 'contact_lost_unrecovered': 1, 'navigate_failed': 1}.


**Paired t35fm vs a1f (smoke, 2 common cells):** t35fm 0/2 = 0.0 % vs a1f 1/2 = 50.0 %; Δ -50.0 pp; discordant 0/1; p = 1.000.

| by | level | t35fm | a1f | Δ pp |
|---|---|---|---|---|
| stratum | repose/face | 0/2 = 0.0 % | 1/2 = 50.0 % | -50.0 |
| fixture | step | 0/1 = 0.0 % | 0/1 = 0.0 % | +0.0 |
| fixture | wall | 0/1 = 0.0 % | 1/1 = 100.0 % | -100.0 |
| tool | 043_phillips_screwdriver | 0/2 = 0.0 % | 1/2 = 50.0 % | -50.0 |
| grasp family | A-handle | 0/1 = 0.0 % | 1/1 = 100.0 % | -100.0 |
| grasp family | T-handle | 0/1 = 0.0 % | 0/1 = 0.0 % | +0.0 |
| object | Epson_DURABrite_Ul | 0/1 = 0.0 % | 1/1 = 100.0 % | -100.0 |
| object | Markings_Letter_Ho | 0/1 = 0.0 % | 0/1 = 0.0 % | +0.0 |


**t35fm skill mechanism (cells where the skill was attempted: 2 of 2; face cells 2):** complete support→rotate→release sequences 0; settled face changes 0; blocker available 2; pivot kinds {'table_edge': 2}; termination reasons {'no_tool_contact': 1, 'excessive_force_drive': 1}.


**Paired t35m vs a1f (smoke, 8 common cells):** t35m 1/8 = 12.5 % vs a1f 4/8 = 50.0 %; Δ -37.5 pp; discordant 0/3; p = 0.250.

| by | level | t35m | a1f | Δ pp |
|---|---|---|---|---|
| stratum | reorientation/face | 1/4 = 25.0 % | 3/4 = 75.0 % | -50.0 |
| stratum | repose/face | 0/4 = 0.0 % | 1/4 = 25.0 % | -25.0 |
| fixture | block | 1/2 = 50.0 % | 2/2 = 100.0 % | -50.0 |
| fixture | step | 0/4 = 0.0 % | 1/4 = 25.0 % | -25.0 |
| fixture | wall | 0/2 = 0.0 % | 1/2 = 50.0 % | -50.0 |
| tool | 030_fork | 1/2 = 50.0 % | 1/2 = 50.0 % | +0.0 |
| tool | 031_spoon | 0/1 = 0.0 % | 0/1 = 0.0 % | +0.0 |
| tool | 042_adjustable_wrench | 0/1 = 0.0 % | 0/1 = 0.0 % | +0.0 |
| tool | 043_phillips_screwdriver | 0/4 = 0.0 % | 3/4 = 75.0 % | -75.0 |
| grasp family | A-handle | 0/3 = 0.0 % | 3/3 = 100.0 % | -100.0 |
| grasp family | T-handle | 1/4 = 25.0 % | 1/4 = 25.0 % | +0.0 |
| grasp family | T-mid | 0/1 = 0.0 % | 0/1 = 0.0 % | +0.0 |
| object | BUNNY_RATTLE | 0/2 = 0.0 % | 1/2 = 50.0 % | -50.0 |
| object | Epson_DURABrite_Ul | 0/2 = 0.0 % | 1/2 = 50.0 % | -50.0 |
| object | Markings_Letter_Ho | 0/2 = 0.0 % | 0/2 = 0.0 % | +0.0 |
| object | Wooden_ABC_123_Blo | 1/2 = 50.0 % | 2/2 = 100.0 % | -50.0 |


**t35m skill mechanism (cells where the skill was attempted: 8 of 8; face cells 8):** complete support→rotate→release sequences 0; settled face changes 0; blocker available 8; pivot kinds {'fixture': 2, 'table_edge': 6}; termination reasons {'handback_after_support': 2, 'contact_lost_unrecovered': 2, 'none': 1, 'no_tool_contact': 1, 'excessive_force_drive': 1, 'unreachable_prepose': 1}.


## 2b. Development controllers (smoke blocker cells; confirmation set = 105 face tasks on the 30 non-smoke objects, v2 scenes)

- smoke t35d vs a1f on 191 common cells: 105/191 = 55.0 % vs 114/191 = 59.7 %, Δ -4.7 pp, discordant 3/12, p = 0.035
- smoke t35f vs a1f on 24 common cells: 15/24 = 62.5 % vs 17/24 = 70.8 %, Δ -8.3 pp, discordant 0/2, p = 0.500
- smoke t35fm vs a1f on 2 common cells: 0/2 = 0.0 % vs 1/2 = 50.0 %, Δ -50.0 pp, discordant 0/1, p = 1.000
- smoke t35m vs a1f on 8 common cells: 1/8 = 12.5 % vs 4/8 = 50.0 %, Δ -37.5 pp, discordant 0/3, p = 0.250

**Offline tick-0 gate table** (gate35.py, 164 paired smoke cells, 46 face cells; a gated controller's outcome equals the chosen record's outcome):
| gate | success | cells where the skill fires | Δ vs a1f (pp) | p |
|---|---|---|---|---|
| never (a1f) | 93/164 = 56.7 % | 0 | +0.0 | 1.000 |
| always (t35d) | 87/164 = 53.0 % | 46 | -3.7 | 0.070 |
| geo: blocker | 93/164 = 56.7 % | 5 | +0.0 | 1.000 |
| geo: blocker or ease>=0.5 | 87/164 = 53.0 % | 46 | -3.7 | 0.070 |
| geo: blocker or ease>=1.0 | 87/164 = 53.0 % | 40 | -3.7 | 0.070 |
| geo: blocker or ease>=2.0 | 88/164 = 53.7 % | 18 | -3.0 | 0.062 |
| geo: blocker or ease>=3.0 | 93/164 = 56.7 % | 5 | +0.0 | 1.000 |
| oracle (upper bound) | 94/164 = 57.3 % | 1 | +0.6 | 1.000 |


## 3. Teacher gate (seed repeats of four development contexts)

| context (tool-grasp, object, fixture, scene) | seed outcomes |
|---|---|
| 031_spoon-g0_Ecoforms_Pla_none_v2_o_trtr_none_rot_17 | s0: incomplete, face no, episode ok |
| 031_spoon-g0_Epson_DURABr_none_v2_o_tetr_none_pose_02 | s0: complete, face yes, episode fail; s1: complete, face yes, episode fail; s2: complete, face yes, episode fail |
| 031_spoon-g3_Markings_Let_fix_v2_o_tete_id_pose_20 | s0: complete, face no, episode fail; s1: incomplete, face no, episode fail; s2: incomplete, face no, episode fail |
| 031_spoon-g3_Wooden_ABC_1_none_v2_o_tetr_none_pose_11 | s0: incomplete, face no, episode fail |
| 033_spatula-g0_BUNNY_RATTLE_fix_v2_o_tetr_id_rot_38 | s0: incomplete, face no, episode fail |
| 033_spatula-g1_008_pudding__none_v2_o_trte_none_pose_20 | s0: incomplete, face no, episode fail |
| 033_spatula-g3_Epson_DURABr_none_v2_o_tete_none_pose_05 | s0: complete, face yes, episode ok; s1: complete, face yes, episode ok; s2: complete, face yes, episode ok |
| 043_phillips_screwdriver-g0_008_pudding__none_v2_o_trte_ | s0: incomplete, face no, episode fail |
| 043_phillips_screwdriver-g0_BUNNY_RATTLE_fix_v2_o_tete_i | s0: incomplete, face no, episode ok |
| 043_phillips_screwdriver-g0_Ecoforms_Pla_none_v2_o_trtr_ | s0: incomplete, face no, episode ok |
| 043_phillips_screwdriver-g0_Epson_DURABr_none_v2_o_tete_ | s0: complete, face yes, episode ok; s1: complete, face yes, episode ok; s2: complete, face yes, episode ok |
| 043_phillips_screwdriver-g0_Markings_Let_none_v2_o_tete_ | s0: incomplete, face no, episode fail |
| 043_phillips_screwdriver-g0_Wooden_ABC_1_none_v2_o_tetr_ | s0: incomplete, face no, episode fail |
| 048_hammer-g2_BUNNY_RATTLE_fix_v2_o_tetr_id_pose_14 | s0: incomplete, face no, episode fail |
| 048_hammer-g2_Ecoforms_Pla_fix_v2_o_trtr_ood_pose_32 | s0: incomplete, face no, episode fail |
| 048_hammer-g2_Markings_Let_none_v2_o_tetr_none_rot_32 | s0: incomplete, face no, episode ok |


## 4. Collection (play35; charged ticks include every counterfactual branch and settle tick)

| arm | sessions | charged ticks | decisions | restores | unique nodes | edges | settled face changes | face changes / 1k ticks | teacher complete | teacher face changes | wall h |
|---|---|---|---|---|---|---|---|---|---|---|---|
| GB | 0/11 complete (of 12) | 85470 | 119 | 2100 | 48 | 931 | 153 | 1.79 | 18/357 | 17/357 | 1.74 |
