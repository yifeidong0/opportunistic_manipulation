# Phase 3.5 results

Generated 2026-11-10 15:10 CET by `scripts/v35/analyze35.py` from immutable records under `results/phase_3_5/`. Counts with denominators; paired exact McNemar tests; Wilson 95 % intervals. Pending work is marked.

## 1. Broad core (Phase 2.10b suite, 1,039 trials, rigid attachment)

| controller | success | 95 % CI | status | invalid starts | mount drift > 2 mm/2° | end reasons |
|---|---|---|---|---|---|---|
| a1f | 414/781 = 53.0 % | [49.5, 56.5] | 258 pending | 90 | 36 | [(None, 632), ('cube_lost', 79), ('tcp_out_of_workspace', 66), ('unsafe_force', 4)] |


**a1f by stratum / fixture** (n so far):

| stratum | success |
|---|---|
| reorientation/face | 28/122 = 23.0 % |
| reorientation/yaw | 99/130 = 76.2 % |
| repose/face | 7/114 = 6.1 % |
| repose/yaw | 35/140 = 25.0 % |
| reposition/None | 245/275 = 89.1 % |

| fixture | success |
|---|---|
| block | 60/102 = 58.8 % |
| none | 136/252 = 54.0 % |
| rail | 24/44 = 54.5 % |
| step | 91/158 = 57.6 % |
| wall | 103/225 = 45.8 % |


| tool (historical assignment) | success |
|---|---|
| 004_sugar_box | 16/29 = 55.2 % |
| 005_tomato_soup_can | 4/26 = 15.4 % |
| 007_tuna_fish_can | 10/23 = 43.5 % |
| 011_banana | 14/24 = 58.3 % |
| 013_apple | 9/21 = 42.9 % |
| 026_sponge | 17/28 = 60.7 % |
| 030_fork | 17/27 = 63.0 % |
| 031_spoon | 10/23 = 43.5 % |
| 032_knife | 45/78 = 57.7 % |
| 037_scissors | 45/84 = 53.6 % |
| 040_large_marker | 14/28 = 50.0 % |
| 042_adjustable_wrench | 13/26 = 50.0 % |
| 043_phillips_screwdriver | 11/25 = 44.0 % |
| 044_flat_screwdriver | 14/21 = 66.7 % |
| 050_medium_clamp | 22/29 = 75.9 % |
| 051_large_clamp | 41/75 = 54.7 % |
| 055_baseball | 41/76 = 53.9 % |
| 056_tennis_ball | 16/26 = 61.5 % |
| 065-a_cups | 15/30 = 50.0 % |
| 072-b_toy_airplane | 40/82 = 48.8 % |


**a1f face-change failure taxonomy** (201 failed of 236 face trials so far):
| bucket | count |
|---|---|
| no tip (< 20 deg) | 54 |
| object lost | 35 |
| tcp_out_of_workspace | 33 |
| partial tilt 20-60 deg | 27 |
| tipped, wrong face / not settled | 20 |
| invalid start | 16 |
| tipped and fell back | 12 |
| unsafe_force | 2 |
| no contact | 2 |


## 2. Smoke matrix (6 tools × 4 grasps × 6 development objects × {none, fixture} = 288 cells; development-exposed scenes)

| controller | success | 95 % CI | status | init collisions |
|---|---|---|---|---|
| a1f | 171/288 = 59.4 % | [53.6, 64.9] | 0 pending | 1 |
| t35d | 119/224 = 53.1 % | [46.6, 59.6] | 64 pending | 1 |


**Paired t35d vs a1f (smoke, 224 common cells):** t35d 119/224 = 53.1 % vs a1f 132/224 = 58.9 %; Δ -5.8 pp; discordant 4/17; p = 0.007.

| by | level | t35d | a1f | Δ pp |
|---|---|---|---|---|
| stratum | reorientation/face | 15/40 = 37.5 % | 23/40 = 57.5 % | -20.0 |
| stratum | reorientation/yaw | 22/37 = 59.5 % | 24/37 = 64.9 % | -5.4 |
| stratum | repose/face | 4/20 = 20.0 % | 6/20 = 30.0 % | -10.0 |
| stratum | repose/yaw | 6/45 = 13.3 % | 7/45 = 15.6 % | -2.2 |
| stratum | reposition/None | 72/82 = 87.8 % | 72/82 = 87.8 % | +0.0 |
| fixture | block | 13/19 = 68.4 % | 13/19 = 68.4 % | +0.0 |
| fixture | none | 64/110 = 58.2 % | 68/110 = 61.8 % | -3.6 |
| fixture | rail | 3/6 = 50.0 % | 3/6 = 50.0 % | +0.0 |
| fixture | step | 20/41 = 48.8 % | 21/41 = 51.2 % | -2.4 |
| fixture | wall | 19/48 = 39.6 % | 27/48 = 56.2 % | -16.7 |
| tool | 030_fork | 19/40 = 47.5 % | 22/40 = 55.0 % | -7.5 |
| tool | 031_spoon | 23/35 = 65.7 % | 24/35 = 68.6 % | -2.9 |
| tool | 033_spatula | 22/36 = 61.1 % | 25/36 = 69.4 % | -8.3 |
| tool | 042_adjustable_wrench | 21/36 = 58.3 % | 21/36 = 58.3 % | +0.0 |
| tool | 043_phillips_screwdriver | 15/37 = 40.5 % | 19/37 = 51.4 % | -10.8 |
| tool | 048_hammer | 19/40 = 47.5 % | 21/40 = 52.5 % | -5.0 |
| grasp family | A-handle | 22/38 = 57.9 % | 21/38 = 55.3 % | +2.6 |
| grasp family | T-handle | 36/78 = 46.2 % | 42/78 = 53.8 % | -7.7 |
| grasp family | T-head | 26/47 = 55.3 % | 28/47 = 59.6 % | -4.3 |
| grasp family | T-mid | 35/61 = 57.4 % | 41/61 = 67.2 % | -9.8 |
| object | 008_pudding_box | 21/36 = 58.3 % | 24/36 = 66.7 % | -8.3 |
| object | BUNNY_RATTLE | 20/39 = 51.3 % | 23/39 = 59.0 % | -7.7 |
| object | Ecoforms_Plant_Con | 19/39 = 48.7 % | 21/39 = 53.8 % | -5.1 |
| object | Epson_DURABrite_Ul | 23/35 = 65.7 % | 24/35 = 68.6 % | -2.9 |
| object | Markings_Letter_Ho | 15/39 = 38.5 % | 17/39 = 43.6 % | -5.1 |
| object | Wooden_ABC_123_Blo | 21/36 = 58.3 % | 23/36 = 63.9 % | -5.6 |


**t35d skill mechanism (cells where the skill was attempted: 105 of 224; face cells 60):** complete support→rotate→release sequences 19; settled face changes 9; blocker available 15; pivot kinds {'table_edge': 100, 'fixture': 5}; termination reasons {'none': 24, 'rotate_timeout': 21, 'contact_lost_unrecovered': 20, 'unreachable_prepose': 15, 'face_changed': 9, 'stalled_unrecovered': 6, 'no_tool_contact': 6, 'navigate_failed': 3}.


## 2b. Development controllers (smoke blocker cells; confirmation set = 105 face tasks on the 30 non-smoke objects, v2 scenes)

- smoke t35d vs a1f on 224 common cells: 119/224 = 53.1 % vs 132/224 = 58.9 %, Δ -5.8 pp, discordant 4/17, p = 0.007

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


## 4. Collection (play35; charged ticks include every counterfactual branch and settle tick)

| arm | sessions | charged ticks | decisions | restores | unique nodes | edges | settled face changes | face changes / 1k ticks | teacher complete | teacher face changes | wall h |
|---|---|---|---|---|---|---|---|---|---|---|---|
| G | 3/6 complete (of 12) | 66327 | 157 | 2746 | 53 | 1216 | 129 | 1.94 | 0/0 | 0/0 | 0.97 |
| GB | 12/12 complete (of 12) | 190358 | 259 | 4570 | 68 | 2026 | 301 | 1.58 | 46/777 | 40/777 | 4.59 |
