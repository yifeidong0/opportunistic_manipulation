# Phase 3.5 results

Generated 2026-11-10 17:00 CET by `scripts/v35/analyze35.py` from immutable records under `results/phase_3_5/`. Counts with denominators; paired exact McNemar tests; Wilson 95 % intervals. Pending work is marked.

## 1. Broad core (Phase 2.10b suite, 1,039 trials, rigid attachment)

| controller | success | 95 % CI | status | invalid starts | mount drift > 2 mm/2° | end reasons |
|---|---|---|---|---|---|---|
| a1f | 548/1039 = 52.7 % | [49.7, 55.8] | 0 pending | 119 | 46 | [(None, 840), ('cube_lost', 110), ('tcp_out_of_workspace', 83), ('unsafe_force', 6)] |
| t35 | 94/187 = 50.3 % | [43.2, 57.4] | 852 pending | 20 | 12 | [(None, 146), ('tcp_out_of_workspace', 22), ('cube_lost', 17), ('unsafe_force', 2)] |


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


**t35 by stratum / fixture** (n so far):

| stratum | success |
|---|---|
| reorientation/face | 5/32 = 15.6 % |
| reorientation/yaw | 25/37 = 67.6 % |
| repose/face | 3/28 = 10.7 % |
| repose/yaw | 8/28 = 28.6 % |
| reposition/None | 53/62 = 85.5 % |

| fixture | success |
|---|---|
| block | 14/27 = 51.9 % |
| none | 30/56 = 53.6 % |
| rail | 5/9 = 55.6 % |
| step | 22/43 = 51.2 % |
| wall | 23/52 = 44.2 % |


| tool (historical assignment) | success |
|---|---|
| 004_sugar_box | 7/11 = 63.6 % |
| 005_tomato_soup_can | 0/6 = 0.0 % |
| 007_tuna_fish_can | 1/4 = 25.0 % |
| 011_banana | 6/9 = 66.7 % |
| 013_apple | 1/2 = 50.0 % |
| 026_sponge | 2/7 = 28.6 % |
| 030_fork | 5/7 = 71.4 % |
| 031_spoon | 1/3 = 33.3 % |
| 032_knife | 8/22 = 36.4 % |
| 037_scissors | 11/18 = 61.1 % |
| 040_large_marker | 1/5 = 20.0 % |
| 042_adjustable_wrench | 5/8 = 62.5 % |
| 043_phillips_screwdriver | 3/8 = 37.5 % |
| 044_flat_screwdriver | 4/6 = 66.7 % |
| 050_medium_clamp | 7/8 = 87.5 % |
| 051_large_clamp | 12/22 = 54.5 % |
| 055_baseball | 8/12 = 66.7 % |
| 056_tennis_ball | 3/4 = 75.0 % |
| 065-a_cups | 3/7 = 42.9 % |
| 072-b_toy_airplane | 6/18 = 33.3 % |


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


**t35 face-change failure taxonomy** (52 failed of 60 face trials so far):
| bucket | count |
|---|---|
| tcp_out_of_workspace | 12 |
| no tip (< 20 deg) | 10 |
| object lost | 7 |
| partial tilt 20-60 deg | 7 |
| tipped, wrong face / not settled | 6 |
| tipped and fell back | 5 |
| invalid start | 4 |
| unsafe_force | 1 |


**Paired t35 vs a1f (core, 187 common trials):** t35 94/187 = 50.3 % vs a1f 94/187 = 50.3 %; Δ +0.0 pp; discordant 5/5; exact McNemar p = 1.000.


## 2. Smoke matrix (6 tools × 4 grasps × 6 development objects × {none, fixture} = 288 cells; development-exposed scenes)

| controller | success | 95 % CI | status | init collisions |
|---|---|---|---|---|
| a1f | 171/288 = 59.4 % | [53.6, 64.9] | 0 pending | 1 |
| t35c | 172/288 = 59.7 % | [54.0, 65.2] | 0 pending | 1 |
| t35d | 119/224 = 53.1 % | [46.6, 59.6] | 64 pending | 1 |
| w35 | 7/10 = 70.0 % | [39.7, 89.2] | 278 pending | 0 |
| w35gb | 167/288 = 58.0 % | [52.2, 63.5] | 0 pending | 1 |


**Paired t35c vs a1f (smoke, 288 common cells):** t35c 172/288 = 59.7 % vs a1f 171/288 = 59.4 %; Δ +0.3 pp; discordant 8/7; p = 1.000.

| by | level | t35c | a1f | Δ pp |
|---|---|---|---|---|
| stratum | reorientation/face | 23/47 = 48.9 % | 27/47 = 57.4 % | -8.5 |
| stratum | reorientation/yaw | 30/52 = 57.7 % | 30/52 = 57.7 % | +0.0 |
| stratum | repose/face | 17/28 = 60.7 % | 12/28 = 42.9 % | +17.9 |
| stratum | repose/yaw | 9/55 = 16.4 % | 9/55 = 16.4 % | +0.0 |
| stratum | reposition/None | 93/106 = 87.7 % | 93/106 = 87.7 % | +0.0 |
| fixture | block | 19/26 = 73.1 % | 19/26 = 73.1 % | +0.0 |
| fixture | none | 96/144 = 66.7 % | 93/144 = 64.6 % | +2.1 |
| fixture | rail | 3/8 = 37.5 % | 3/8 = 37.5 % | +0.0 |
| fixture | step | 26/54 = 48.1 % | 26/54 = 48.1 % | +0.0 |
| fixture | wall | 28/56 = 50.0 % | 30/56 = 53.6 % | -3.6 |
| tool | 030_fork | 28/48 = 58.3 % | 29/48 = 60.4 % | -2.1 |
| tool | 031_spoon | 33/48 = 68.8 % | 34/48 = 70.8 % | -2.1 |
| tool | 033_spatula | 30/48 = 62.5 % | 29/48 = 60.4 % | +2.1 |
| tool | 042_adjustable_wrench | 30/48 = 62.5 % | 29/48 = 60.4 % | +2.1 |
| tool | 043_phillips_screwdriver | 26/48 = 54.2 % | 25/48 = 52.1 % | +2.1 |
| tool | 048_hammer | 25/48 = 52.1 % | 25/48 = 52.1 % | +0.0 |
| grasp family | A-handle | 33/48 = 68.8 % | 30/48 = 62.5 % | +6.2 |
| grasp family | T-handle | 48/96 = 50.0 % | 49/96 = 51.0 % | -1.0 |
| grasp family | T-head | 42/72 = 58.3 % | 43/72 = 59.7 % | -1.4 |
| grasp family | T-mid | 49/72 = 68.1 % | 49/72 = 68.1 % | +0.0 |
| object | 008_pudding_box | 31/48 = 64.6 % | 30/48 = 62.5 % | +2.1 |
| object | BUNNY_RATTLE | 29/48 = 60.4 % | 29/48 = 60.4 % | +0.0 |
| object | Ecoforms_Plant_Con | 26/48 = 54.2 % | 28/48 = 58.3 % | -4.2 |
| object | Epson_DURABrite_Ul | 37/48 = 77.1 % | 33/48 = 68.8 % | +8.3 |
| object | Markings_Letter_Ho | 22/48 = 45.8 % | 23/48 = 47.9 % | -2.1 |
| object | Wooden_ABC_123_Blo | 27/48 = 56.2 % | 28/48 = 58.3 % | -2.1 |


**t35c skill mechanism (cells where the skill was attempted: 52 of 288; face cells 75):** complete support→rotate→release sequences 29; settled face changes 18; blocker available 6; pivot kinds {'table_edge': 50, 'fixture': 2}; termination reasons {'face_changed': 18, 'rotate_timeout': 13, 'none': 12, 'stalled_unrecovered': 2, 'no_tool_contact': 2, 'excessive_force_drive': 1, 'navigate_failed': 1, 'contact_lost_unrecovered': 1}.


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


**Paired w35 vs a1f (smoke, 10 common cells):** w35 7/10 = 70.0 % vs a1f 5/10 = 50.0 %; Δ +20.0 pp; discordant 2/0; p = 0.500.

| by | level | w35 | a1f | Δ pp |
|---|---|---|---|---|
| stratum | reorientation/face | 2/3 = 66.7 % | 2/3 = 66.7 % | +0.0 |
| stratum | reorientation/yaw | 2/3 = 66.7 % | 1/3 = 33.3 % | +33.3 |
| stratum | repose/yaw | 1/2 = 50.0 % | 0/2 = 0.0 % | +50.0 |
| stratum | reposition/None | 2/2 = 100.0 % | 2/2 = 100.0 % | +0.0 |
| fixture | none | 4/5 = 80.0 % | 3/5 = 60.0 % | +20.0 |
| fixture | step | 3/3 = 100.0 % | 2/3 = 66.7 % | +33.3 |
| fixture | wall | 0/2 = 0.0 % | 0/2 = 0.0 % | +0.0 |
| tool | 030_fork | 1/2 = 50.0 % | 1/2 = 50.0 % | +0.0 |
| tool | 033_spatula | 1/1 = 100.0 % | 1/1 = 100.0 % | +0.0 |
| tool | 042_adjustable_wrench | 3/5 = 60.0 % | 1/5 = 20.0 % | +40.0 |
| tool | 043_phillips_screwdriver | 1/1 = 100.0 % | 1/1 = 100.0 % | +0.0 |
| tool | 048_hammer | 1/1 = 100.0 % | 1/1 = 100.0 % | +0.0 |
| grasp family | A-handle | 1/2 = 50.0 % | 1/2 = 50.0 % | +0.0 |
| grasp family | T-handle | 4/5 = 80.0 % | 3/5 = 60.0 % | +20.0 |
| grasp family | T-mid | 2/3 = 66.7 % | 1/3 = 33.3 % | +33.3 |
| object | 008_pudding_box | 3/3 = 100.0 % | 1/3 = 33.3 % | +66.7 |
| object | BUNNY_RATTLE | 1/3 = 33.3 % | 1/3 = 33.3 % | +0.0 |
| object | Ecoforms_Plant_Con | 1/1 = 100.0 % | 1/1 = 100.0 % | +0.0 |
| object | Epson_DURABrite_Ul | 1/1 = 100.0 % | 1/1 = 100.0 % | +0.0 |
| object | Wooden_ABC_123_Blo | 1/2 = 50.0 % | 1/2 = 50.0 % | +0.0 |


**w35 skill mechanism (cells where the skill was attempted: 0 of 10; face cells 3):** complete support→rotate→release sequences 0; settled face changes 0; blocker available 0; pivot kinds {}; termination reasons {}.


**Paired w35gb vs a1f (smoke, 288 common cells):** w35gb 167/288 = 58.0 % vs a1f 171/288 = 59.4 %; Δ -1.4 pp; discordant 28/32; p = 0.699.

| by | level | w35gb | a1f | Δ pp |
|---|---|---|---|---|
| stratum | reorientation/face | 23/47 = 48.9 % | 27/47 = 57.4 % | -8.5 |
| stratum | reorientation/yaw | 33/52 = 63.5 % | 30/52 = 57.7 % | +5.8 |
| stratum | repose/face | 11/28 = 39.3 % | 12/28 = 42.9 % | -3.6 |
| stratum | repose/yaw | 13/55 = 23.6 % | 9/55 = 16.4 % | +7.3 |
| stratum | reposition/None | 87/106 = 82.1 % | 93/106 = 87.7 % | -5.7 |
| fixture | block | 15/26 = 57.7 % | 19/26 = 73.1 % | -15.4 |
| fixture | none | 93/144 = 64.6 % | 93/144 = 64.6 % | +0.0 |
| fixture | rail | 3/8 = 37.5 % | 3/8 = 37.5 % | +0.0 |
| fixture | step | 32/54 = 59.3 % | 26/54 = 48.1 % | +11.1 |
| fixture | wall | 24/56 = 42.9 % | 30/56 = 53.6 % | -10.7 |
| tool | 030_fork | 25/48 = 52.1 % | 29/48 = 60.4 % | -8.3 |
| tool | 031_spoon | 33/48 = 68.8 % | 34/48 = 70.8 % | -2.1 |
| tool | 033_spatula | 25/48 = 52.1 % | 29/48 = 60.4 % | -8.3 |
| tool | 042_adjustable_wrench | 33/48 = 68.8 % | 29/48 = 60.4 % | +8.3 |
| tool | 043_phillips_screwdriver | 22/48 = 45.8 % | 25/48 = 52.1 % | -6.2 |
| tool | 048_hammer | 29/48 = 60.4 % | 25/48 = 52.1 % | +8.3 |
| grasp family | A-handle | 29/48 = 60.4 % | 30/48 = 62.5 % | -2.1 |
| grasp family | T-handle | 53/96 = 55.2 % | 49/96 = 51.0 % | +4.2 |
| grasp family | T-head | 38/72 = 52.8 % | 43/72 = 59.7 % | -6.9 |
| grasp family | T-mid | 47/72 = 65.3 % | 49/72 = 68.1 % | -2.8 |
| object | 008_pudding_box | 34/48 = 70.8 % | 30/48 = 62.5 % | +8.3 |
| object | BUNNY_RATTLE | 32/48 = 66.7 % | 29/48 = 60.4 % | +6.2 |
| object | Ecoforms_Plant_Con | 26/48 = 54.2 % | 28/48 = 58.3 % | -4.2 |
| object | Epson_DURABrite_Ul | 31/48 = 64.6 % | 33/48 = 68.8 % | -4.2 |
| object | Markings_Letter_Ho | 21/48 = 43.8 % | 23/48 = 47.9 % | -4.2 |
| object | Wooden_ABC_123_Blo | 23/48 = 47.9 % | 28/48 = 58.3 % | -10.4 |


**w35gb skill mechanism (cells where the skill was attempted: 0 of 288; face cells 75):** complete support→rotate→release sequences 0; settled face changes 0; blocker available 0; pivot kinds {}; termination reasons {}.


## 2b. Development controllers (smoke blocker cells; confirmation set = 105 face tasks on the 30 non-smoke objects, v2 scenes)

- confirm a1f: 42/105 = 40.0 % (0 pending)
- confirm t35c: 25/57 = 43.9 % (48 pending)
  - paired t35c vs a1f on 57 common confirm tasks: 25/57 = 43.9 % vs 24/57 = 42.1 %, Δ +1.8 pp, discordant 7/6, p = 1.000
- smoke t35c vs a1f on 288 common cells: 172/288 = 59.7 % vs 171/288 = 59.4 %, Δ +0.3 pp, discordant 8/7, p = 1.000
- smoke t35d vs a1f on 224 common cells: 119/224 = 53.1 % vs 132/224 = 58.9 %, Δ -5.8 pp, discordant 4/17, p = 0.007
- smoke w35 vs a1f on 10 common cells: 7/10 = 70.0 % vs 5/10 = 50.0 %, Δ +20.0 pp, discordant 2/0, p = 0.500
- smoke w35gb vs a1f on 288 common cells: 167/288 = 58.0 % vs 171/288 = 59.4 %, Δ -1.4 pp, discordant 28/32, p = 0.699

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
| U | 12/12 complete (of 12) | 178043 | 434 | 7502 | 70 | 3317 | 247 | 1.39 | 0/0 | 0/0 | 2.14 |
| G | 12/12 complete (of 12) | 182329 | 417 | 7268 | 80 | 3218 | 369 | 2.02 | 0/0 | 0/0 | 2.51 |
| GB | 12/12 complete (of 12) | 190358 | 259 | 4570 | 68 | 2026 | 301 | 1.58 | 46/777 | 40/777 | 4.59 |


## 5. World models on the same held-out set (96345 ticks, 42247 contact ticks; hash-defined 20 % validation episodes of the U+G+GB play, never in any W35 training; free-running rollouts, rotation deg / COM position cm; smaller is better)

| model (training data) | contact h1 | contact h5 | contact h10 | all windows h10 |
|---|---|---|---|---|
| no-motion baseline | 2.03 / 0.30 | 6.57 / 1.12 | 9.72 / 1.79 | 6.48 / 1.19 |
| W32 | 1.99 / 0.23 | 7.37 / 0.96 | 11.87 / 1.66 | 7.47 / 1.10 |
| W35u | 1.78 / 0.21 | 6.04 / 0.78 | 9.33 / 1.30 | 6.06 / 0.94 |
| W35g | 1.77 / 0.21 | 6.15 / 0.80 | 9.67 / 1.36 | 6.52 / 1.01 |
| W35gb | 1.83 / 0.22 | 6.39 / 0.83 | 9.93 / 1.38 | 6.71 / 0.99 |
| W35 | 1.71 / 0.20 | 5.66 / 0.72 | 8.83 / 1.20 | 5.60 / 0.88 |


## 6. Skill outcome model O35 (882 tip35 attempts; leave-one-object-out)
| head | rate | LOO AUC | Brier (model / base) |
|---|---|---|---|
| face | 0.056 | 0.665 | 0.073 / 0.052 |
| complete | 0.074 | 0.681 | 0.092 / 0.068 |
| loss | 0.426 | 0.675 | 0.227 / 0.245 |
