# Phase 3.5 results

Generated 2026-11-10 13:37 CET by `scripts/v35/analyze35.py` from immutable records under `results/phase_3_5/`. Counts with denominators; paired exact McNemar tests; Wilson 95 % intervals. Pending work is marked.

## 1. Broad core (Phase 2.10b suite, 1,039 trials, rigid attachment)

| controller | success | 95 % CI | status | invalid starts | mount drift > 2 mm/2° | end reasons |
|---|---|---|---|---|---|---|
| a1f | 303/546 = 55.5 % | [51.3, 59.6] | 493 pending | 71 | 290 | [(None, 453), ('cube_lost', 52), ('tcp_out_of_workspace', 40), ('unsafe_force', 1)] |


**a1f by stratum / fixture** (n so far):

| stratum | success |
|---|---|
| reorientation/face | 21/87 = 24.1 % |
| reorientation/yaw | 68/88 = 77.3 % |
| repose/face | 5/78 = 6.4 % |
| repose/yaw | 35/98 = 35.7 % |
| reposition/None | 174/195 = 89.2 % |

| fixture | success |
|---|---|
| block | 44/78 = 56.4 % |
| none | 100/172 = 58.1 % |
| rail | 17/34 = 50.0 % |
| step | 69/113 = 61.1 % |
| wall | 73/149 = 49.0 % |


| tool (historical assignment) | success |
|---|---|
| 004_sugar_box | 18/25 = 72.0 % |
| 005_tomato_soup_can | 2/20 = 10.0 % |
| 007_tuna_fish_can | 9/17 = 52.9 % |
| 011_banana | 9/18 = 50.0 % |
| 013_apple | 6/13 = 46.2 % |
| 026_sponge | 11/20 = 55.0 % |
| 030_fork | 12/23 = 52.2 % |
| 031_spoon | 7/11 = 63.6 % |
| 032_knife | 39/60 = 65.0 % |
| 037_scissors | 34/61 = 55.7 % |
| 040_large_marker | 12/22 = 54.5 % |
| 042_adjustable_wrench | 12/19 = 63.2 % |
| 043_phillips_screwdriver | 6/18 = 33.3 % |
| 044_flat_screwdriver | 7/11 = 63.6 % |
| 050_medium_clamp | 12/19 = 63.2 % |
| 051_large_clamp | 28/50 = 56.0 % |
| 055_baseball | 26/45 = 57.8 % |
| 056_tennis_ball | 12/18 = 66.7 % |
| 065-a_cups | 11/18 = 61.1 % |
| 072-b_toy_airplane | 30/58 = 51.7 % |


**a1f face-change failure taxonomy** (139 failed of 165 face trials so far):
| bucket | count |
|---|---|
| no tip (< 20 deg) | 35 |
| partial tilt 20-60 deg | 23 |
| tipped, wrong face / not settled | 20 |
| object lost | 20 |
| tcp_out_of_workspace | 18 |
| invalid start | 13 |
| tipped and fell back | 6 |
| no contact | 3 |
| unsafe_force | 1 |


## 2. Smoke matrix (6 tools × 4 grasps × 6 development objects × {none, fixture} = 288 cells; development-exposed scenes)

| controller | success | 95 % CI | status | init collisions |
|---|---|---|---|---|
| a1f | 175/288 = 60.8 % | [55.0, 66.2] | 0 pending | 1 |
| t35d | 104/186 = 55.9 % | [48.7, 62.9] | 102 pending | 1 |
| t35f | 10/15 = 66.7 % | [41.7, 84.8] | 273 pending | 0 |
| t35m | 1/3 = 33.3 % | [6.1, 79.2] | 285 pending | 0 |


**Paired t35d vs a1f (smoke, 186 common cells):** t35d 104/186 = 55.9 % vs a1f 113/186 = 60.8 %; Δ -4.8 pp; discordant 3/12; p = 0.035.

| by | level | t35d | a1f | Δ pp |
|---|---|---|---|---|
| stratum | reorientation/face | 13/35 = 37.1 % | 17/35 = 48.6 % | -11.4 |
| stratum | reorientation/yaw | 17/26 = 65.4 % | 17/26 = 65.4 % | +0.0 |
| stratum | repose/face | 5/17 = 29.4 % | 10/17 = 58.8 % | -29.4 |
| stratum | repose/yaw | 6/38 = 15.8 % | 6/38 = 15.8 % | +0.0 |
| stratum | reposition/None | 63/70 = 90.0 % | 63/70 = 90.0 % | +0.0 |
| fixture | block | 10/14 = 71.4 % | 11/14 = 78.6 % | -7.1 |
| fixture | none | 57/95 = 60.0 % | 60/95 = 63.2 % | -3.2 |
| fixture | rail | 2/5 = 40.0 % | 2/5 = 40.0 % | +0.0 |
| fixture | step | 17/34 = 50.0 % | 18/34 = 52.9 % | -2.9 |
| fixture | wall | 18/38 = 47.4 % | 22/38 = 57.9 % | -10.5 |
| tool | 030_fork | 16/33 = 48.5 % | 19/33 = 57.6 % | -9.1 |
| tool | 031_spoon | 21/30 = 70.0 % | 23/30 = 76.7 % | -6.7 |
| tool | 033_spatula | 19/31 = 61.3 % | 21/31 = 67.7 % | -6.5 |
| tool | 042_adjustable_wrench | 16/30 = 53.3 % | 15/30 = 50.0 % | +3.3 |
| tool | 043_phillips_screwdriver | 14/29 = 48.3 % | 17/29 = 58.6 % | -10.3 |
| tool | 048_hammer | 18/33 = 54.5 % | 18/33 = 54.5 % | +0.0 |
| grasp family | A-handle | 21/32 = 65.6 % | 23/32 = 71.9 % | -6.2 |
| grasp family | T-handle | 32/61 = 52.5 % | 32/61 = 52.5 % | +0.0 |
| grasp family | T-head | 19/38 = 50.0 % | 23/38 = 60.5 % | -10.5 |
| grasp family | T-mid | 32/55 = 58.2 % | 35/55 = 63.6 % | -5.5 |
| object | 008_pudding_box | 20/31 = 64.5 % | 22/31 = 71.0 % | -6.5 |
| object | BUNNY_RATTLE | 16/31 = 51.6 % | 18/31 = 58.1 % | -6.5 |
| object | Ecoforms_Plant_Con | 20/33 = 60.6 % | 19/33 = 57.6 % | +3.0 |
| object | Epson_DURABrite_Ul | 20/30 = 66.7 % | 25/30 = 83.3 % | -16.7 |
| object | Markings_Letter_Ho | 12/34 = 35.3 % | 13/34 = 38.2 % | -2.9 |
| object | Wooden_ABC_123_Blo | 16/27 = 59.3 % | 16/27 = 59.3 % | +0.0 |


**t35d skill mechanism (cells where the skill was attempted: 90 of 186; face cells 52):** complete support→rotate→release sequences 17; settled face changes 12; blocker available 6; pivot kinds {'table_edge': 88, 'fixture': 2}; termination reasons {'contact_lost_unrecovered': 16, 'unreachable_prepose': 16, 'none': 15, 'rotate_timeout': 12, 'face_changed': 12, 'no_tool_contact': 10, 'stalled_unrecovered': 5, 'navigate_failed': 4}.


**Paired t35f vs a1f (smoke, 15 common cells):** t35f 10/15 = 66.7 % vs a1f 11/15 = 73.3 %; Δ -6.7 pp; discordant 0/1; p = 1.000.

| by | level | t35f | a1f | Δ pp |
|---|---|---|---|---|
| stratum | reorientation/face | 6/7 = 85.7 % | 6/7 = 85.7 % | +0.0 |
| stratum | repose/face | 4/8 = 50.0 % | 5/8 = 62.5 % | -12.5 |
| fixture | block | 1/1 = 100.0 % | 1/1 = 100.0 % | +0.0 |
| fixture | none | 5/8 = 62.5 % | 5/8 = 62.5 % | +0.0 |
| fixture | step | 1/2 = 50.0 % | 1/2 = 50.0 % | +0.0 |
| fixture | wall | 3/4 = 75.0 % | 4/4 = 100.0 % | -25.0 |
| tool | 043_phillips_screwdriver | 10/15 = 66.7 % | 11/15 = 73.3 % | -6.7 |
| grasp family | A-handle | 4/5 = 80.0 % | 5/5 = 100.0 % | -20.0 |
| grasp family | T-handle | 6/10 = 60.0 % | 6/10 = 60.0 % | +0.0 |
| object | 008_pudding_box | 1/2 = 50.0 % | 1/2 = 50.0 % | +0.0 |
| object | BUNNY_RATTLE | 1/1 = 100.0 % | 1/1 = 100.0 % | +0.0 |
| object | Ecoforms_Plant_Con | 2/2 = 100.0 % | 2/2 = 100.0 % | +0.0 |
| object | Epson_DURABrite_Ul | 3/4 = 75.0 % | 4/4 = 100.0 % | -25.0 |
| object | Markings_Letter_Ho | 0/2 = 0.0 % | 0/2 = 0.0 % | +0.0 |
| object | Wooden_ABC_123_Blo | 3/4 = 75.0 % | 3/4 = 75.0 % | +0.0 |


**t35f skill mechanism (cells where the skill was attempted: 4 of 15; face cells 15):** complete support→rotate→release sequences 0; settled face changes 0; blocker available 1; pivot kinds {'table_edge': 4}; termination reasons {'none': 2, 'contact_lost_unrecovered': 1, 'navigate_failed': 1}.


**Paired t35m vs a1f (smoke, 3 common cells):** t35m 1/3 = 33.3 % vs a1f 2/3 = 66.7 %; Δ -33.3 pp; discordant 0/1; p = 1.000.

| by | level | t35m | a1f | Δ pp |
|---|---|---|---|---|
| stratum | reorientation/face | 1/1 = 100.0 % | 1/1 = 100.0 % | +0.0 |
| stratum | repose/face | 0/2 = 0.0 % | 1/2 = 50.0 % | -50.0 |
| fixture | block | 1/1 = 100.0 % | 1/1 = 100.0 % | +0.0 |
| fixture | step | 0/1 = 0.0 % | 0/1 = 0.0 % | +0.0 |
| fixture | wall | 0/1 = 0.0 % | 1/1 = 100.0 % | -100.0 |
| tool | 030_fork | 1/1 = 100.0 % | 1/1 = 100.0 % | +0.0 |
| tool | 043_phillips_screwdriver | 0/2 = 0.0 % | 1/2 = 50.0 % | -50.0 |
| grasp family | A-handle | 0/1 = 0.0 % | 1/1 = 100.0 % | -100.0 |
| grasp family | T-handle | 1/2 = 50.0 % | 1/2 = 50.0 % | +0.0 |
| object | Epson_DURABrite_Ul | 0/1 = 0.0 % | 1/1 = 100.0 % | -100.0 |
| object | Markings_Letter_Ho | 0/1 = 0.0 % | 0/1 = 0.0 % | +0.0 |
| object | Wooden_ABC_123_Blo | 1/1 = 100.0 % | 1/1 = 100.0 % | +0.0 |


**t35m skill mechanism (cells where the skill was attempted: 3 of 3; face cells 3):** complete support→rotate→release sequences 0; settled face changes 0; blocker available 3; pivot kinds {'table_edge': 3}; termination reasons {'contact_lost_unrecovered': 1, 'no_tool_contact': 1, 'excessive_force_drive': 1}.


## 2b. Development controllers (smoke blocker cells; confirmation set = 105 face tasks on the 30 non-smoke objects, v2 scenes)

- smoke t35d vs a1f on 186 common cells: 104/186 = 55.9 % vs 113/186 = 60.8 %, Δ -4.8 pp, discordant 3/12, p = 0.035
- smoke t35f vs a1f on 15 common cells: 10/15 = 66.7 % vs 11/15 = 73.3 %, Δ -6.7 pp, discordant 0/1, p = 1.000
- smoke t35m vs a1f on 3 common cells: 1/3 = 33.3 % vs 2/3 = 66.7 %, Δ -33.3 pp, discordant 0/1, p = 1.000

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
| GB | 0/8 complete (of 12) | 60893 | 88 | 1542 | 32 | 683 | 82 | 1.35 | 17/264 | 16/264 | 1.27 |
