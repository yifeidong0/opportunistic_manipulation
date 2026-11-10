# Phase 3.5 results

Generated 2026-11-10 14:10 CET by `scripts/v35/analyze35.py` from immutable records under `results/phase_3_5/`. Counts with denominators; paired exact McNemar tests; Wilson 95 % intervals. Pending work is marked.

## 1. Broad core (Phase 2.10b suite, 1,039 trials, rigid attachment)

| controller | success | 95 % CI | status | invalid starts | mount drift > 2 mm/2° | end reasons |
|---|---|---|---|---|---|---|
| a1f | 104/201 = 51.7 % | [44.9, 58.6] | 838 pending | 24 | 15 | [(None, 159), ('cube_lost', 22), ('tcp_out_of_workspace', 18), ('unsafe_force', 2)] |


**a1f by stratum / fixture** (n so far):

| stratum | success |
|---|---|
| reorientation/face | 6/33 = 18.2 % |
| reorientation/yaw | 27/38 = 71.1 % |
| repose/face | 3/31 = 9.7 % |
| repose/yaw | 8/30 = 26.7 % |
| reposition/None | 60/69 = 87.0 % |

| fixture | success |
|---|---|
| block | 14/27 = 51.9 % |
| none | 34/58 = 58.6 % |
| rail | 5/9 = 55.6 % |
| step | 22/46 = 47.8 % |
| wall | 29/61 = 47.5 % |


| tool (historical assignment) | success |
|---|---|
| 004_sugar_box | 7/12 = 58.3 % |
| 005_tomato_soup_can | 0/4 = 0.0 % |
| 007_tuna_fish_can | 2/5 = 40.0 % |
| 011_banana | 6/9 = 66.7 % |
| 013_apple | 1/2 = 50.0 % |
| 026_sponge | 3/7 = 42.9 % |
| 030_fork | 6/10 = 60.0 % |
| 031_spoon | 2/4 = 50.0 % |
| 032_knife | 10/24 = 41.7 % |
| 037_scissors | 10/18 = 55.6 % |
| 040_large_marker | 2/6 = 33.3 % |
| 042_adjustable_wrench | 4/8 = 50.0 % |
| 043_phillips_screwdriver | 4/10 = 40.0 % |
| 044_flat_screwdriver | 5/6 = 83.3 % |
| 050_medium_clamp | 7/8 = 87.5 % |
| 051_large_clamp | 12/23 = 52.2 % |
| 055_baseball | 8/12 = 66.7 % |
| 056_tennis_ball | 6/7 = 85.7 % |
| 065-a_cups | 3/8 = 37.5 % |
| 072-b_toy_airplane | 6/18 = 33.3 % |


**a1f face-change failure taxonomy** (55 failed of 64 face trials so far):
| bucket | count |
|---|---|
| tcp_out_of_workspace | 12 |
| partial tilt 20-60 deg | 11 |
| no tip (< 20 deg) | 10 |
| object lost | 8 |
| invalid start | 5 |
| tipped, wrong face / not settled | 5 |
| tipped and fell back | 3 |
| unsafe_force | 1 |


## 2. Smoke matrix (6 tools × 4 grasps × 6 development objects × {none, fixture} = 288 cells; development-exposed scenes)

| controller | success | 95 % CI | status | init collisions |
|---|---|---|---|---|
| a1f | 76/138 = 55.1 % | [46.7, 63.1] | 150 pending | 1 |
| t35d | 35/75 = 46.7 % | [35.8, 57.8] | 213 pending | 1 |


**Paired t35d vs a1f (smoke, 75 common cells):** t35d 35/75 = 46.7 % vs a1f 38/75 = 50.7 %; Δ -4.0 pp; discordant 2/5; p = 0.453.

| by | level | t35d | a1f | Δ pp |
|---|---|---|---|---|
| stratum | reorientation/face | 5/15 = 33.3 % | 6/15 = 40.0 % | -6.7 |
| stratum | reorientation/yaw | 7/13 = 53.8 % | 7/13 = 53.8 % | +0.0 |
| stratum | repose/face | 2/8 = 25.0 % | 3/8 = 37.5 % | -12.5 |
| stratum | repose/yaw | 4/18 = 22.2 % | 5/18 = 27.8 % | -5.6 |
| stratum | reposition/None | 17/21 = 81.0 % | 17/21 = 81.0 % | +0.0 |
| fixture | block | 1/3 = 33.3 % | 1/3 = 33.3 % | +0.0 |
| fixture | none | 17/36 = 47.2 % | 18/36 = 50.0 % | -2.8 |
| fixture | rail | 2/3 = 66.7 % | 2/3 = 66.7 % | +0.0 |
| fixture | step | 9/17 = 52.9 % | 9/17 = 52.9 % | +0.0 |
| fixture | wall | 6/16 = 37.5 % | 8/16 = 50.0 % | -12.5 |
| tool | 030_fork | 3/12 = 25.0 % | 3/12 = 25.0 % | +0.0 |
| tool | 031_spoon | 10/14 = 71.4 % | 10/14 = 71.4 % | +0.0 |
| tool | 033_spatula | 6/12 = 50.0 % | 8/12 = 66.7 % | -16.7 |
| tool | 042_adjustable_wrench | 2/11 = 18.2 % | 2/11 = 18.2 % | +0.0 |
| tool | 043_phillips_screwdriver | 5/11 = 45.5 % | 5/11 = 45.5 % | +0.0 |
| tool | 048_hammer | 9/15 = 60.0 % | 10/15 = 66.7 % | -6.7 |
| grasp family | A-handle | 6/11 = 54.5 % | 5/11 = 45.5 % | +9.1 |
| grasp family | T-handle | 14/30 = 46.7 % | 16/30 = 53.3 % | -6.7 |
| grasp family | T-head | 8/16 = 50.0 % | 9/16 = 56.2 % | -6.2 |
| grasp family | T-mid | 7/18 = 38.9 % | 8/18 = 44.4 % | -5.6 |
| object | 008_pudding_box | 5/14 = 35.7 % | 7/14 = 50.0 % | -14.3 |
| object | BUNNY_RATTLE | 7/15 = 46.7 % | 8/15 = 53.3 % | -6.7 |
| object | Ecoforms_Plant_Con | 5/12 = 41.7 % | 5/12 = 41.7 % | +0.0 |
| object | Epson_DURABrite_Ul | 10/15 = 66.7 % | 10/15 = 66.7 % | +0.0 |
| object | Markings_Letter_Ho | 2/8 = 25.0 % | 2/8 = 25.0 % | +0.0 |
| object | Wooden_ABC_123_Blo | 6/11 = 54.5 % | 6/11 = 54.5 % | +0.0 |


**t35d skill mechanism (cells where the skill was attempted: 41 of 75; face cells 23):** complete support→rotate→release sequences 7; settled face changes 2; blocker available 4; pivot kinds {'table_edge': 40, 'fixture': 1}; termination reasons {'none': 11, 'contact_lost_unrecovered': 8, 'rotate_timeout': 7, 'unreachable_prepose': 5, 'stalled_unrecovered': 4, 'face_changed': 2, 'no_tool_contact': 2, 'navigate_failed': 2}.


## 2b. Development controllers (smoke blocker cells; confirmation set = 105 face tasks on the 30 non-smoke objects, v2 scenes)

- smoke t35d vs a1f on 75 common cells: 35/75 = 46.7 % vs 38/75 = 50.7 %, Δ -4.0 pp, discordant 2/5, p = 0.453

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
| GB | 4/4 complete (of 12) | 65120 | 81 | 1440 | 27 | 639 | 98 | 1.50 | 7/243 | 5/243 | 1.41 |
