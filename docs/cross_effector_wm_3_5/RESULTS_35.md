# Phase 3.5 results

Generated 2026-11-10 17:10 CET by `scripts/v35/analyze35.py` from immutable records under `results/phase_3_5/`. Counts with denominators; paired exact McNemar tests; Wilson 95 % intervals. Pending work is marked.

## 1. Broad core (Phase 2.10b suite, 1,039 trials, rigid attachment)

| controller | success | 95 % CI | status | invalid starts | mount drift > 2 mm/2° | end reasons |
|---|---|---|---|---|---|---|
| a1f | 548/1039 = 52.7 % | [49.7, 55.8] | 0 pending | 119 | 46 | [(None, 840), ('cube_lost', 110), ('tcp_out_of_workspace', 83), ('unsafe_force', 6)] |
| t35 | 145/286 = 50.7 % | [44.9, 56.4] | 753 pending | 31 | 17 | [(None, 228), ('tcp_out_of_workspace', 32), ('cube_lost', 24), ('unsafe_force', 2)] |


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
| reorientation/face | 9/48 = 18.8 % |
| reorientation/yaw | 38/52 = 73.1 % |
| repose/face | 3/42 = 7.1 % |
| repose/yaw | 12/49 = 24.5 % |
| reposition/None | 83/95 = 87.4 % |

| fixture | success |
|---|---|
| block | 21/40 = 52.5 % |
| none | 51/94 = 54.3 % |
| rail | 10/17 = 58.8 % |
| step | 26/54 = 48.1 % |
| wall | 37/81 = 45.7 % |


| tool (historical assignment) | success |
|---|---|
| 004_sugar_box | 8/14 = 57.1 % |
| 005_tomato_soup_can | 1/9 = 11.1 % |
| 007_tuna_fish_can | 4/9 = 44.4 % |
| 011_banana | 7/11 = 63.6 % |
| 013_apple | 4/8 = 50.0 % |
| 026_sponge | 5/11 = 45.5 % |
| 030_fork | 8/14 = 57.1 % |
| 031_spoon | 3/6 = 50.0 % |
| 032_knife | 18/34 = 52.9 % |
| 037_scissors | 16/29 = 55.2 % |
| 040_large_marker | 3/8 = 37.5 % |
| 042_adjustable_wrench | 7/12 = 58.3 % |
| 043_phillips_screwdriver | 4/12 = 33.3 % |
| 044_flat_screwdriver | 5/7 = 71.4 % |
| 050_medium_clamp | 9/10 = 90.0 % |
| 051_large_clamp | 14/30 = 46.7 % |
| 055_baseball | 10/17 = 58.8 % |
| 056_tennis_ball | 7/9 = 77.8 % |
| 065-a_cups | 3/9 = 33.3 % |
| 072-b_toy_airplane | 9/27 = 33.3 % |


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


**t35 face-change failure taxonomy** (78 failed of 90 face trials so far):
| bucket | count |
|---|---|
| tcp_out_of_workspace | 18 |
| no tip (< 20 deg) | 18 |
| partial tilt 20-60 deg | 12 |
| tipped, wrong face / not settled | 10 |
| object lost | 9 |
| invalid start | 5 |
| tipped and fell back | 5 |
| unsafe_force | 1 |


**Paired t35 vs a1f (core, 286 common trials):** t35 145/286 = 50.7 % vs a1f 149/286 = 52.1 %; Δ -1.4 pp; discordant 7/11; exact McNemar p = 0.481.


## 2. Smoke matrix (6 tools × 4 grasps × 6 development objects × {none, fixture} = 288 cells; development-exposed scenes)

| controller | success | 95 % CI | status | init collisions |
|---|---|---|---|---|
| a1f | 171/288 = 59.4 % | [53.6, 64.9] | 0 pending | 1 |
| t35c | 172/288 = 59.7 % | [54.0, 65.2] | 0 pending | 1 |
| t35d | 119/224 = 53.1 % | [46.6, 59.6] | 64 pending | 1 |
| w35 | 25/46 = 54.3 % | [40.2, 67.8] | 242 pending | 0 |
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


**Paired w35 vs a1f (smoke, 46 common cells):** w35 25/46 = 54.3 % vs a1f 24/46 = 52.2 %; Δ +2.2 pp; discordant 7/6; p = 1.000.

| by | level | w35 | a1f | Δ pp |
|---|---|---|---|---|
| stratum | reorientation/face | 6/10 = 60.0 % | 4/10 = 40.0 % | +20.0 |
| stratum | reorientation/yaw | 5/9 = 55.6 % | 6/9 = 66.7 % | -11.1 |
| stratum | repose/face | 1/3 = 33.3 % | 1/3 = 33.3 % | +0.0 |
| stratum | repose/yaw | 2/12 = 16.7 % | 3/12 = 25.0 % | -8.3 |
| stratum | reposition/None | 11/12 = 91.7 % | 10/12 = 83.3 % | +8.3 |
| fixture | block | 2/2 = 100.0 % | 1/2 = 50.0 % | +50.0 |
| fixture | none | 11/21 = 52.4 % | 11/21 = 52.4 % | +0.0 |
| fixture | rail | 1/1 = 100.0 % | 1/1 = 100.0 % | +0.0 |
| fixture | step | 9/11 = 81.8 % | 6/11 = 54.5 % | +27.3 |
| fixture | wall | 2/11 = 18.2 % | 5/11 = 45.5 % | -27.3 |
| tool | 030_fork | 3/8 = 37.5 % | 3/8 = 37.5 % | +0.0 |
| tool | 031_spoon | 6/8 = 75.0 % | 5/8 = 62.5 % | +12.5 |
| tool | 033_spatula | 4/8 = 50.0 % | 6/8 = 75.0 % | -25.0 |
| tool | 042_adjustable_wrench | 4/8 = 50.0 % | 1/8 = 12.5 % | +37.5 |
| tool | 043_phillips_screwdriver | 3/6 = 50.0 % | 3/6 = 50.0 % | +0.0 |
| tool | 048_hammer | 5/8 = 62.5 % | 6/8 = 75.0 % | -12.5 |
| grasp family | A-handle | 4/8 = 50.0 % | 3/8 = 37.5 % | +12.5 |
| grasp family | T-handle | 10/17 = 58.8 % | 9/17 = 52.9 % | +5.9 |
| grasp family | T-head | 4/9 = 44.4 % | 5/9 = 55.6 % | -11.1 |
| grasp family | T-mid | 7/12 = 58.3 % | 7/12 = 58.3 % | +0.0 |
| object | 008_pudding_box | 6/10 = 60.0 % | 6/10 = 60.0 % | +0.0 |
| object | BUNNY_RATTLE | 3/7 = 42.9 % | 4/7 = 57.1 % | -14.3 |
| object | Ecoforms_Plant_Con | 4/9 = 44.4 % | 3/9 = 33.3 % | +11.1 |
| object | Epson_DURABrite_Ul | 6/8 = 75.0 % | 6/8 = 75.0 % | +0.0 |
| object | Markings_Letter_Ho | 2/6 = 33.3 % | 2/6 = 33.3 % | +0.0 |
| object | Wooden_ABC_123_Blo | 4/6 = 66.7 % | 3/6 = 50.0 % | +16.7 |


**w35 skill mechanism (cells where the skill was attempted: 0 of 46; face cells 13):** complete support→rotate→release sequences 0; settled face changes 0; blocker available 0; pivot kinds {}; termination reasons {}.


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
- smoke w35 vs a1f on 46 common cells: 25/46 = 54.3 % vs 24/46 = 52.2 %, Δ +2.2 pp, discordant 7/6, p = 1.000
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


## 4b. Tool/grasp selection suite (1,039 tasks; frozen selections SELECTIONS_FREEZE_35.json; inner controller t35; executed in salted-hash task order, so the completed prefix is a balanced subset)

| arm | success (completed tasks) | 95 % CI | status | init collisions (counted as failures) | distinct configurations |
|---|---|---|---|---|---|
| fixed | 13/23 = 56.5 % | [36.8, 74.4] | 1016 pending | 2 | 1 |
| random | 11/24 = 45.8 % | [27.9, 64.9] | 1015 pending | 0 | 170 |
| geo | 11/23 = 47.8 % | [29.2, 67.0] | 1016 pending | 0 | 1 |
| TG | 14/24 = 58.3 % | [38.8, 75.5] | 1015 pending | 0 | 15 |
| T | 0/0 | [0.0, 0.0] | 1039 pending | 0 | 3 |
| G | 1/5 = 20.0 % | [3.6, 62.4] | 1034 pending | 1 | 3 |
| catfix | 0/0 | [0.0, 0.0] | 1039 pending | 0 | 4 |

- paired TG vs fixed on 23 common tasks: 14/23 = 60.9 % vs 13/23 = 56.5 %, Δ +4.3 pp, discordant 2/1, exact McNemar p = 1.000
- paired TG vs geo on 23 common tasks: 14/23 = 60.9 % vs 11/23 = 47.8 %, Δ +13.0 pp, discordant 3/0, exact McNemar p = 0.250
- paired TG vs random on 24 common tasks: 14/24 = 58.3 % vs 11/24 = 45.8 %, Δ +12.5 pp, discordant 4/1, exact McNemar p = 0.375
- paired geo vs fixed on 23 common tasks: 11/23 = 47.8 % vs 13/23 = 56.5 %, Δ -8.7 pp, discordant 1/3, exact McNemar p = 0.625
- paired random vs fixed on 23 common tasks: 11/23 = 47.8 % vs 13/23 = 56.5 %, Δ -8.7 pp, discordant 1/3, exact McNemar p = 0.625

**Holm correction over H1 (core, t35 vs a1f) and H2 (selection, TG vs fixed):** adjusted p = 0.961 (H1), 1.000 (H2).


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
