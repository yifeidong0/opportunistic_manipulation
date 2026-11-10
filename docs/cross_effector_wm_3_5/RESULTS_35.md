# Phase 3.5 results

Generated 2026-11-10 16:00 CET by `scripts/v35/analyze35.py` from immutable records under `results/phase_3_5/`. Counts with denominators; paired exact McNemar tests; Wilson 95 % intervals. Pending work is marked.

## 1. Broad core (Phase 2.10b suite, 1,039 trials, rigid attachment)

| controller | success | 95 % CI | status | invalid starts | mount drift > 2 mm/2° | end reasons |
|---|---|---|---|---|---|---|
| a1f | 548/1039 = 52.7 % | [49.7, 55.8] | 0 pending | 119 | 46 | [(None, 840), ('cube_lost', 110), ('tcp_out_of_workspace', 83), ('unsafe_force', 6)] |


**a1f by stratum / fixture** (n so far):

| stratum | success |
|---|---|
| reorientation/face | 37/160 = 23.1 % |
| reorientation/yaw | 139/180 = 77.2 % |
| repose/face | 9/159 = 5.7 % |
| repose/yaw | 44/180 = 24.4 % |
| reposition/None | 319/360 = 88.6 % |

| fixture | success |
|---|---|
| block | 68/127 = 53.5 % |
| none | 190/347 = 54.8 % |
| rail | 31/64 = 48.4 % |
| step | 120/205 = 58.5 % |
| wall | 139/296 = 47.0 % |


| tool (historical assignment) | success |
|---|---|
| 004_sugar_box | 21/35 = 60.0 % |
| 005_tomato_soup_can | 5/35 = 14.3 % |
| 007_tuna_fish_can | 16/29 = 55.2 % |
| 011_banana | 18/34 = 52.9 % |
| 013_apple | 18/35 = 51.4 % |
| 026_sponge | 22/35 = 62.9 % |
| 030_fork | 21/36 = 58.3 % |
| 031_spoon | 18/34 = 52.9 % |
| 032_knife | 54/103 = 52.4 % |
| 037_scissors | 58/104 = 55.8 % |
| 040_large_marker | 18/34 = 52.9 % |
| 042_adjustable_wrench | 17/34 = 50.0 % |
| 043_phillips_screwdriver | 15/35 = 42.9 % |
| 044_flat_screwdriver | 23/35 = 65.7 % |
| 050_medium_clamp | 24/36 = 66.7 % |
| 051_large_clamp | 55/104 = 52.9 % |
| 055_baseball | 54/105 = 51.4 % |
| 056_tennis_ball | 20/34 = 58.8 % |
| 065-a_cups | 21/38 = 55.3 % |
| 072-b_toy_airplane | 50/104 = 48.1 % |


**a1f face-change failure taxonomy** (273 failed of 319 face trials so far):
| bucket | count |
|---|---|
| no tip (< 20 deg) | 69 |
| object lost | 50 |
| partial tilt 20-60 deg | 39 |
| tcp_out_of_workspace | 38 |
| tipped, wrong face / not settled | 30 |
| invalid start | 28 |
| tipped and fell back | 14 |
| no contact | 3 |
| unsafe_force | 2 |


## 2. Smoke matrix (6 tools × 4 grasps × 6 development objects × {none, fixture} = 288 cells; development-exposed scenes)

| controller | success | 95 % CI | status | init collisions |
|---|---|---|---|---|
| a1f | 171/288 = 59.4 % | [53.6, 64.9] | 0 pending | 1 |
| t35d | 119/224 = 53.1 % | [46.6, 59.6] | 64 pending | 1 |
| w35gb | 37/64 = 57.8 % | [45.6, 69.1] | 224 pending | 1 |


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


**Paired w35gb vs a1f (smoke, 64 common cells):** w35gb 37/64 = 57.8 % vs a1f 35/64 = 54.7 %; Δ +3.1 pp; discordant 8/6; p = 0.791.

| by | level | w35gb | a1f | Δ pp |
|---|---|---|---|---|
| stratum | reorientation/face | 7/13 = 53.8 % | 5/13 = 38.5 % | +15.4 |
| stratum | reorientation/yaw | 6/10 = 60.0 % | 7/10 = 70.0 % | -10.0 |
| stratum | repose/face | 2/5 = 40.0 % | 2/5 = 40.0 % | +0.0 |
| stratum | repose/yaw | 5/15 = 33.3 % | 4/15 = 26.7 % | +6.7 |
| stratum | reposition/None | 17/21 = 81.0 % | 17/21 = 81.0 % | +0.0 |
| fixture | block | 2/2 = 100.0 % | 1/2 = 50.0 % | +50.0 |
| fixture | none | 16/30 = 53.3 % | 16/30 = 53.3 % | +0.0 |
| fixture | rail | 2/2 = 100.0 % | 2/2 = 100.0 % | +0.0 |
| fixture | step | 13/16 = 81.2 % | 9/16 = 56.2 % | +25.0 |
| fixture | wall | 4/14 = 28.6 % | 7/14 = 50.0 % | -21.4 |
| tool | 030_fork | 4/10 = 40.0 % | 3/10 = 30.0 % | +10.0 |
| tool | 031_spoon | 10/12 = 83.3 % | 9/12 = 75.0 % | +8.3 |
| tool | 033_spatula | 7/11 = 63.6 % | 8/11 = 72.7 % | -9.1 |
| tool | 042_adjustable_wrench | 5/9 = 55.6 % | 2/9 = 22.2 % | +33.3 |
| tool | 043_phillips_screwdriver | 3/9 = 33.3 % | 4/9 = 44.4 % | -11.1 |
| tool | 048_hammer | 8/13 = 61.5 % | 9/13 = 69.2 % | -7.7 |
| grasp family | A-handle | 5/10 = 50.0 % | 4/10 = 40.0 % | +10.0 |
| grasp family | T-handle | 16/26 = 61.5 % | 15/26 = 57.7 % | +3.8 |
| grasp family | T-head | 6/13 = 46.2 % | 8/13 = 61.5 % | -15.4 |
| grasp family | T-mid | 10/15 = 66.7 % | 8/15 = 53.3 % | +13.3 |
| object | 008_pudding_box | 9/11 = 81.8 % | 7/11 = 63.6 % | +18.2 |
| object | BUNNY_RATTLE | 6/12 = 50.0 % | 7/12 = 58.3 % | -8.3 |
| object | Ecoforms_Plant_Con | 5/12 = 41.7 % | 5/12 = 41.7 % | +0.0 |
| object | Epson_DURABrite_Ul | 10/12 = 83.3 % | 9/12 = 75.0 % | +8.3 |
| object | Markings_Letter_Ho | 2/8 = 25.0 % | 2/8 = 25.0 % | +0.0 |
| object | Wooden_ABC_123_Blo | 5/9 = 55.6 % | 5/9 = 55.6 % | +0.0 |


**w35gb skill mechanism (cells where the skill was attempted: 0 of 64; face cells 18):** complete support→rotate→release sequences 0; settled face changes 0; blocker available 0; pivot kinds {}; termination reasons {}.


## 2b. Development controllers (smoke blocker cells; confirmation set = 105 face tasks on the 30 non-smoke objects, v2 scenes)

- confirm a1f: 13/30 = 43.3 % (75 pending)
- smoke t35d vs a1f on 224 common cells: 119/224 = 53.1 % vs 132/224 = 58.9 %, Δ -5.8 pp, discordant 4/17, p = 0.007
- smoke w35gb vs a1f on 64 common cells: 37/64 = 57.8 % vs 35/64 = 54.7 %, Δ +3.1 pp, discordant 8/6, p = 0.791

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
| U | 6/8 complete (of 12) | 91919 | 229 | 3978 | 47 | 1760 | 128 | 1.39 | 0/0 | 0/0 | 1.21 |
| G | 12/12 complete (of 12) | 182329 | 417 | 7268 | 80 | 3218 | 369 | 2.02 | 0/0 | 0/0 | 2.51 |
| GB | 12/12 complete (of 12) | 190358 | 259 | 4570 | 68 | 2026 | 301 | 1.58 | 46/777 | 40/777 | 4.59 |
