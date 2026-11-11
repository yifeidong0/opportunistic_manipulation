# Phase 3.5 results

Generated 2026-11-11 07:39 CET by `scripts/v35/analyze35.py` from immutable records under `results/phase_3_5/`. Counts with denominators; paired exact McNemar tests; Wilson 95 % intervals. Pending work is marked.

## 1. Broad core (Phase 2.10b suite, 1,039 trials, rigid attachment)

| controller | success | 95 % CI | status | invalid starts | mount drift > 2 mm/2° | end reasons |
|---|---|---|---|---|---|---|
| a1f | 548/1039 = 52.7 % | [49.7, 55.8] | 0 pending | 119 | 46 | [(None, 840), ('cube_lost', 110), ('tcp_out_of_workspace', 83), ('unsafe_force', 6)] |
| a1k | 72/339 = 21.2 % | [17.2, 25.9] | 0 pending of the 339-trial repose subset (post-hoc variant; identical to a2rk elsewhere) | 54 | 18 | [(None, 205), ('cube_lost', 85), ('tcp_out_of_workspace', 48), ('unsafe_force', 1)] |
| a2r | 75/339 = 22.1 % | [18.0, 26.8] | 0 pending of the 339-trial repose subset (post-hoc variant; identical to a1f elsewhere) | 54 | 22 | [(None, 240), ('cube_lost', 55), ('tcp_out_of_workspace', 39), ('unsafe_force', 5)] |
| a2rk | 638/1039 = 61.4 % | [58.4, 64.3] | 0 pending | 127 | 27 | [(None, 851), ('cube_lost', 136), ('tcp_out_of_workspace', 49), ('unsafe_force', 3)] |
| a3d | 35/126 = 27.8 % | [20.7, 36.2] | 213 pending of the 339-trial repose subset (post-hoc variant; identical to a2rk elsewhere) | 16 | 5 | [(None, 87), ('cube_lost', 32), ('tcp_out_of_workspace', 7)] |
| a3p | 111/339 = 32.7 % | [28.0, 37.9] | 0 pending of the 339-trial repose subset (post-hoc variant; identical to a2rk elsewhere) | 50 | 15 | [(None, 248), ('cube_lost', 65), ('tcp_out_of_workspace', 26)] |
| t35 | 531/1039 = 51.1 % | [48.1, 54.1] | 0 pending | 118 | 44 | [(None, 836), ('tcp_out_of_workspace', 101), ('cube_lost', 94), ('unsafe_force', 8)] |
| t35b | 72/424 = 17.0 % | [13.7, 20.8] | 0 pending of the 424-trial engaged subset (post-hoc variant; identical to t35 elsewhere) | 43 | 25 | [(None, 294), ('cube_lost', 64), ('tcp_out_of_workspace', 62), ('unsafe_force', 4)] |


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


**a1k by stratum / fixture** (n so far):

| stratum | success |
|---|---|
| repose/face | 16/159 = 10.1 % |
| repose/yaw | 56/180 = 31.1 % |

| fixture | success |
|---|---|
| block | 11/41 = 26.8 % |
| none | 24/113 = 21.2 % |
| rail | 4/19 = 21.1 % |
| step | 11/63 = 17.5 % |
| wall | 22/103 = 21.4 % |


| tool (historical assignment) | success |
|---|---|
| 004_sugar_box | 6/12 = 50.0 % |
| 005_tomato_soup_can | 0/11 = 0.0 % |
| 007_tuna_fish_can | 2/7 = 28.6 % |
| 011_banana | 0/11 = 0.0 % |
| 013_apple | 3/12 = 25.0 % |
| 026_sponge | 1/12 = 8.3 % |
| 030_fork | 2/12 = 16.7 % |
| 031_spoon | 5/13 = 38.5 % |
| 032_knife | 7/31 = 22.6 % |
| 037_scissors | 4/33 = 12.1 % |
| 040_large_marker | 2/12 = 16.7 % |
| 042_adjustable_wrench | 3/12 = 25.0 % |
| 043_phillips_screwdriver | 1/12 = 8.3 % |
| 044_flat_screwdriver | 2/11 = 18.2 % |
| 050_medium_clamp | 2/12 = 16.7 % |
| 051_large_clamp | 9/34 = 26.5 % |
| 055_baseball | 10/36 = 27.8 % |
| 056_tennis_ball | 3/9 = 33.3 % |
| 065-a_cups | 3/12 = 25.0 % |
| 072-b_toy_airplane | 7/35 = 20.0 % |


**a2r by stratum / fixture** (n so far):

| stratum | success |
|---|---|
| repose/face | 10/159 = 6.3 % |
| repose/yaw | 65/180 = 36.1 % |

| fixture | success |
|---|---|
| block | 9/41 = 22.0 % |
| none | 29/113 = 25.7 % |
| rail | 3/19 = 15.8 % |
| step | 18/63 = 28.6 % |
| wall | 16/103 = 15.5 % |


| tool (historical assignment) | success |
|---|---|
| 004_sugar_box | 6/12 = 50.0 % |
| 005_tomato_soup_can | 0/11 = 0.0 % |
| 007_tuna_fish_can | 3/7 = 42.9 % |
| 011_banana | 0/11 = 0.0 % |
| 013_apple | 2/12 = 16.7 % |
| 026_sponge | 4/12 = 33.3 % |
| 030_fork | 3/12 = 25.0 % |
| 031_spoon | 2/13 = 15.4 % |
| 032_knife | 6/31 = 19.4 % |
| 037_scissors | 8/33 = 24.2 % |
| 040_large_marker | 0/12 = 0.0 % |
| 042_adjustable_wrench | 3/12 = 25.0 % |
| 043_phillips_screwdriver | 3/12 = 25.0 % |
| 044_flat_screwdriver | 4/11 = 36.4 % |
| 050_medium_clamp | 1/12 = 8.3 % |
| 051_large_clamp | 8/34 = 23.5 % |
| 055_baseball | 10/36 = 27.8 % |
| 056_tennis_ball | 4/9 = 44.4 % |
| 065-a_cups | 1/12 = 8.3 % |
| 072-b_toy_airplane | 7/35 = 20.0 % |


**a2rk by stratum / fixture** (n so far):

| stratum | success |
|---|---|
| reorientation/face | 44/160 = 27.5 % |
| reorientation/yaw | 158/180 = 87.8 % |
| repose/face | 22/159 = 13.8 % |
| repose/yaw | 82/180 = 45.6 % |
| reposition/None | 332/360 = 92.2 % |

| fixture | success |
|---|---|
| block | 71/127 = 55.9 % |
| none | 223/347 = 64.3 % |
| rail | 42/64 = 65.6 % |
| step | 128/205 = 62.4 % |
| wall | 174/296 = 58.8 % |


| tool (historical assignment) | success |
|---|---|
| 004_sugar_box | 24/35 = 68.6 % |
| 005_tomato_soup_can | 3/35 = 8.6 % |
| 007_tuna_fish_can | 15/29 = 51.7 % |
| 011_banana | 21/34 = 61.8 % |
| 013_apple | 22/35 = 62.9 % |
| 026_sponge | 23/35 = 65.7 % |
| 030_fork | 22/36 = 61.1 % |
| 031_spoon | 19/34 = 55.9 % |
| 032_knife | 70/103 = 68.0 % |
| 037_scissors | 72/104 = 69.2 % |
| 040_large_marker | 20/34 = 58.8 % |
| 042_adjustable_wrench | 19/34 = 55.9 % |
| 043_phillips_screwdriver | 19/35 = 54.3 % |
| 044_flat_screwdriver | 25/35 = 71.4 % |
| 050_medium_clamp | 21/36 = 58.3 % |
| 051_large_clamp | 65/104 = 62.5 % |
| 055_baseball | 66/105 = 62.9 % |
| 056_tennis_ball | 26/34 = 76.5 % |
| 065-a_cups | 27/38 = 71.1 % |
| 072-b_toy_airplane | 59/104 = 56.7 % |


**a3d by stratum / fixture** (n so far):

| stratum | success |
|---|---|
| repose/face | 7/59 = 11.9 % |
| repose/yaw | 28/67 = 41.8 % |

| fixture | success |
|---|---|
| block | 4/13 = 30.8 % |
| none | 15/56 = 26.8 % |
| rail | 2/6 = 33.3 % |
| step | 9/20 = 45.0 % |
| wall | 5/31 = 16.1 % |


| tool (historical assignment) | success |
|---|---|
| 004_sugar_box | 2/6 = 33.3 % |
| 005_tomato_soup_can | 0/6 = 0.0 % |
| 007_tuna_fish_can | 2/2 = 100.0 % |
| 011_banana | 1/5 = 20.0 % |
| 013_apple | 1/6 = 16.7 % |
| 026_sponge | 0/6 = 0.0 % |
| 030_fork | 2/6 = 33.3 % |
| 031_spoon | 0/7 = 0.0 % |
| 032_knife | 3/7 = 42.9 % |
| 037_scissors | 3/8 = 37.5 % |
| 040_large_marker | 1/6 = 16.7 % |
| 042_adjustable_wrench | 1/6 = 16.7 % |
| 043_phillips_screwdriver | 2/7 = 28.6 % |
| 044_flat_screwdriver | 3/6 = 50.0 % |
| 050_medium_clamp | 2/6 = 33.3 % |
| 051_large_clamp | 3/9 = 33.3 % |
| 055_baseball | 2/8 = 25.0 % |
| 056_tennis_ball | 3/5 = 60.0 % |
| 065-a_cups | 2/6 = 33.3 % |
| 072-b_toy_airplane | 2/8 = 25.0 % |


**a3p by stratum / fixture** (n so far):

| stratum | success |
|---|---|
| repose/face | 18/159 = 11.3 % |
| repose/yaw | 93/180 = 51.7 % |

| fixture | success |
|---|---|
| block | 11/41 = 26.8 % |
| none | 40/113 = 35.4 % |
| rail | 7/19 = 36.8 % |
| step | 20/63 = 31.7 % |
| wall | 33/103 = 32.0 % |


| tool (historical assignment) | success |
|---|---|
| 004_sugar_box | 5/12 = 41.7 % |
| 005_tomato_soup_can | 0/11 = 0.0 % |
| 007_tuna_fish_can | 1/7 = 14.3 % |
| 011_banana | 3/11 = 27.3 % |
| 013_apple | 4/12 = 33.3 % |
| 026_sponge | 7/12 = 58.3 % |
| 030_fork | 4/12 = 33.3 % |
| 031_spoon | 3/13 = 23.1 % |
| 032_knife | 12/31 = 38.7 % |
| 037_scissors | 11/33 = 33.3 % |
| 040_large_marker | 1/12 = 8.3 % |
| 042_adjustable_wrench | 2/12 = 16.7 % |
| 043_phillips_screwdriver | 3/12 = 25.0 % |
| 044_flat_screwdriver | 7/11 = 63.6 % |
| 050_medium_clamp | 5/12 = 41.7 % |
| 051_large_clamp | 10/34 = 29.4 % |
| 055_baseball | 14/36 = 38.9 % |
| 056_tennis_ball | 5/9 = 55.6 % |
| 065-a_cups | 4/12 = 33.3 % |
| 072-b_toy_airplane | 10/35 = 28.6 % |


**t35 by stratum / fixture** (n so far):

| stratum | success |
|---|---|
| reorientation/face | 26/160 = 16.2 % |
| reorientation/yaw | 134/180 = 74.4 % |
| repose/face | 9/159 = 5.7 % |
| repose/yaw | 43/180 = 23.9 % |
| reposition/None | 319/360 = 88.6 % |

| fixture | success |
|---|---|
| block | 63/127 = 49.6 % |
| none | 185/347 = 53.3 % |
| rail | 33/64 = 51.6 % |
| step | 115/205 = 56.1 % |
| wall | 135/296 = 45.6 % |


| tool (historical assignment) | success |
|---|---|
| 004_sugar_box | 22/35 = 62.9 % |
| 005_tomato_soup_can | 4/35 = 11.4 % |
| 007_tuna_fish_can | 17/29 = 58.6 % |
| 011_banana | 18/34 = 52.9 % |
| 013_apple | 17/35 = 48.6 % |
| 026_sponge | 19/35 = 54.3 % |
| 030_fork | 18/36 = 50.0 % |
| 031_spoon | 15/34 = 44.1 % |
| 032_knife | 52/103 = 50.5 % |
| 037_scissors | 55/104 = 52.9 % |
| 040_large_marker | 17/34 = 50.0 % |
| 042_adjustable_wrench | 20/34 = 58.8 % |
| 043_phillips_screwdriver | 15/35 = 42.9 % |
| 044_flat_screwdriver | 24/35 = 68.6 % |
| 050_medium_clamp | 25/36 = 69.4 % |
| 051_large_clamp | 52/104 = 50.0 % |
| 055_baseball | 55/105 = 52.4 % |
| 056_tennis_ball | 21/34 = 61.8 % |
| 065-a_cups | 18/38 = 47.4 % |
| 072-b_toy_airplane | 47/104 = 45.2 % |


**t35b by stratum / fixture** (n so far):

| stratum | success |
|---|---|
| reorientation/face | 30/158 = 19.0 % |
| reorientation/yaw | 20/43 = 46.5 % |
| repose/face | 9/149 = 6.0 % |
| repose/yaw | 13/74 = 17.6 % |

| fixture | success |
|---|---|
| block | 13/58 = 22.4 % |
| none | 25/137 = 18.2 % |
| rail | 5/22 = 22.7 % |
| step | 12/79 = 15.2 % |
| wall | 17/128 = 13.3 % |


| tool (historical assignment) | success |
|---|---|
| 004_sugar_box | 5/16 = 31.2 % |
| 005_tomato_soup_can | 0/14 = 0.0 % |
| 007_tuna_fish_can | 2/8 = 25.0 % |
| 011_banana | 3/16 = 18.8 % |
| 013_apple | 1/10 = 10.0 % |
| 026_sponge | 1/12 = 8.3 % |
| 030_fork | 3/17 = 17.6 % |
| 031_spoon | 2/18 = 11.1 % |
| 032_knife | 7/45 = 15.6 % |
| 037_scissors | 8/46 = 17.4 % |
| 040_large_marker | 1/15 = 6.7 % |
| 042_adjustable_wrench | 5/15 = 33.3 % |
| 043_phillips_screwdriver | 1/15 = 6.7 % |
| 044_flat_screwdriver | 5/13 = 38.5 % |
| 050_medium_clamp | 2/11 = 18.2 % |
| 051_large_clamp | 6/39 = 15.4 % |
| 055_baseball | 6/40 = 15.0 % |
| 056_tennis_ball | 6/14 = 42.9 % |
| 065-a_cups | 3/15 = 20.0 % |
| 072-b_toy_airplane | 5/45 = 11.1 % |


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


**a1k face-change failure taxonomy** (143 failed of 159 face trials so far):
| bucket | count |
|---|---|
| object lost | 33 |
| no tip (< 20 deg) | 24 |
| invalid start | 23 |
| tipped, wrong face / not settled | 21 |
| partial tilt 20-60 deg | 17 |
| tcp_out_of_workspace | 15 |
| tipped and fell back | 8 |
| no contact | 2 |


**a2r face-change failure taxonomy** (149 failed of 159 face trials so far):
| bucket | count |
|---|---|
| no tip (< 20 deg) | 35 |
| invalid start | 23 |
| tipped, wrong face / not settled | 23 |
| partial tilt 20-60 deg | 22 |
| object lost | 21 |
| tcp_out_of_workspace | 17 |
| unsafe_force | 3 |
| tipped and fell back | 3 |
| no contact | 2 |


**a2rk face-change failure taxonomy** (253 failed of 319 face trials so far):
| bucket | count |
|---|---|
| object lost | 77 |
| no tip (< 20 deg) | 42 |
| partial tilt 20-60 deg | 41 |
| tipped, wrong face / not settled | 29 |
| invalid start | 28 |
| tcp_out_of_workspace | 21 |
| tipped and fell back | 11 |
| no contact | 3 |
| unsafe_force | 1 |


**a3d face-change failure taxonomy** (52 failed of 59 face trials so far):
| bucket | count |
|---|---|
| object lost | 17 |
| partial tilt 20-60 deg | 8 |
| invalid start | 8 |
| no tip (< 20 deg) | 6 |
| tcp_out_of_workspace | 4 |
| tipped, wrong face / not settled | 4 |
| tipped and fell back | 3 |
| no contact | 2 |


**a3p face-change failure taxonomy** (141 failed of 159 face trials so far):
| bucket | count |
|---|---|
| object lost | 38 |
| invalid start | 23 |
| tipped, wrong face / not settled | 22 |
| partial tilt 20-60 deg | 22 |
| no tip (< 20 deg) | 18 |
| tcp_out_of_workspace | 12 |
| tipped and fell back | 4 |
| no contact | 2 |


**t35 face-change failure taxonomy** (284 failed of 319 face trials so far):
| bucket | count |
|---|---|
| no tip (< 20 deg) | 67 |
| tcp_out_of_workspace | 47 |
| object lost | 46 |
| partial tilt 20-60 deg | 41 |
| tipped, wrong face / not settled | 32 |
| invalid start | 28 |
| tipped and fell back | 17 |
| unsafe_force | 4 |
| no contact | 2 |


**t35b face-change failure taxonomy** (268 failed of 307 face trials so far):
| bucket | count |
|---|---|
| no tip (< 20 deg) | 63 |
| tcp_out_of_workspace | 44 |
| object lost | 44 |
| partial tilt 20-60 deg | 38 |
| tipped, wrong face / not settled | 30 |
| invalid start | 28 |
| tipped and fell back | 16 |
| unsafe_force | 3 |
| no contact | 2 |


**Paired a1k vs a1f (core, 339 common trials):** a1k 72/339 = 21.2 % vs a1f 53/339 = 15.6 %; Δ +5.6 pp; discordant 50/31; exact McNemar p = 0.045.


**Paired a2r vs a1f (core, 339 common trials):** a2r 75/339 = 22.1 % vs a1f 53/339 = 15.6 %; Δ +6.5 pp; discordant 46/24; exact McNemar p = 0.012.


**Paired a2rk vs a1f (core, 1039 common trials):** a2rk 638/1039 = 61.4 % vs a1f 548/1039 = 52.7 %; Δ +8.7 pp; discordant 149/59; exact McNemar p = 0.000.


**Paired a3d vs a1f (core, 126 common trials):** a3d 35/126 = 27.8 % vs a1f 20/126 = 15.9 %; Δ +11.9 pp; discordant 23/8; exact McNemar p = 0.011.


**Paired a3p vs a1f (core, 339 common trials):** a3p 111/339 = 32.7 % vs a1f 53/339 = 15.6 %; Δ +17.1 pp; discordant 72/14; exact McNemar p = 0.000.


**Paired t35 vs a1f (core, 1039 common trials):** t35 531/1039 = 51.1 % vs a1f 548/1039 = 52.7 %; Δ -1.6 pp; discordant 20/37; exact McNemar p = 0.033.


**Paired t35b vs a1f (core, 424 common trials):** t35b 72/424 = 17.0 % vs a1f 77/424 = 18.2 %; Δ -1.2 pp; discordant 27/32; exact McNemar p = 0.603.


**Post-hoc t35b vs a1f on the engaged subset (424 of 424 trials done; the core is previously evaluated for this variant):** t35b 72/424 = 17.0 % vs a1f 77/424 = 18.2 %; Δ -1.2 pp; discordant 27/32; exact McNemar p = 0.603.


**Post-hoc t35b vs t35 on the engaged subset (424 of 424 trials done; the core is previously evaluated for this variant):** t35b 72/424 = 17.0 % vs t35 59/424 = 13.9 %; Δ +3.1 pp; discordant 15/2; exact McNemar p = 0.002.


**Implied full-core t35b (subset re-run + t35 records elsewhere, post-hoc):** 544/1039 = 52.4 % vs a1f 548/1039 = 52.7 %; Δ -0.4 pp; discordant 28/32; p = 0.699.


**Post-hoc a2r vs a1f on the repose subset (339 of 339 trials done; the core is previously evaluated for this variant):** a2r 75/339 = 22.1 % vs a1f 53/339 = 15.6 %; Δ +6.5 pp; discordant 46/24; exact McNemar p = 0.012.


**Implied full-core a2r (subset re-run + a1f records elsewhere, post-hoc):** 570/1039 = 54.9 % vs a1f 548/1039 = 52.7 %; Δ +2.1 pp; discordant 46/24; p = 0.012.


**Post-hoc a3p vs a1f on the repose subset (339 of 339 trials done; the core is previously evaluated for this variant):** a3p 111/339 = 32.7 % vs a1f 53/339 = 15.6 %; Δ +17.1 pp; discordant 72/14; exact McNemar p = 0.000.


**Post-hoc a3p vs a2rk on the repose subset (339 of 339 trials done; the core is previously evaluated for this variant):** a3p 111/339 = 32.7 % vs a2rk 104/339 = 30.7 %; Δ +2.1 pp; discordant 33/26; exact McNemar p = 0.435.


**Implied full-core a3p (subset re-run + a2rk records elsewhere, post-hoc):** 645/1039 = 62.1 % vs a1f 548/1039 = 52.7 %; Δ +9.3 pp; discordant 146/49; p = 0.000.


**Post-hoc a3d vs a1f on the repose subset (126 of 339 trials done; the core is previously evaluated for this variant):** a3d 35/126 = 27.8 % vs a1f 20/126 = 15.9 %; Δ +11.9 pp; discordant 23/8; exact McNemar p = 0.011.


**Post-hoc a3d vs a2rk on the repose subset (126 of 339 trials done; the core is previously evaluated for this variant):** a3d 35/126 = 27.8 % vs a2rk 36/126 = 28.6 %; Δ -0.8 pp; discordant 5/6; exact McNemar p = 1.000.


**Post-hoc a1k vs a1f on the repose subset (339 of 339 trials done; the core is previously evaluated for this variant):** a1k 72/339 = 21.2 % vs a1f 53/339 = 15.6 %; Δ +5.6 pp; discordant 50/31; exact McNemar p = 0.045.


**Post-hoc a1k vs a2rk on the repose subset (339 of 339 trials done; the core is previously evaluated for this variant):** a1k 72/339 = 21.2 % vs a2rk 104/339 = 30.7 %; Δ -9.4 pp; discordant 33/65; exact McNemar p = 0.002.


**Implied full-core a1k (subset re-run + a2rk records elsewhere, post-hoc):** 606/1039 = 58.3 % vs a1f 548/1039 = 52.7 %; Δ +5.6 pp; discordant 124/66; p = 0.000.


## 2. Smoke matrix (6 tools × 4 grasps × 6 development objects × {none, fixture} = 288 cells; development-exposed scenes)

| controller | success | 95 % CI | status | init collisions |
|---|---|---|---|---|
| a1f | 171/288 = 59.4 % | [53.6, 64.9] | 0 pending | 1 |
| a1k | 183/288 = 63.5 % | [57.8, 68.9] | 0 pending | 1 |
| a2e | 9/15 = 60.0 % | [35.7, 80.2] | 273 pending | 0 |
| a2k | 19/58 = 32.8 % | [22.1, 45.6] | 230 pending | 0 |
| a2k_bug | 32/83 = 38.6 % | [28.8, 49.3] | 205 pending | 0 |
| a2p | 20/83 = 24.1 % | [16.2, 34.3] | 205 pending | 0 |
| a2r | 32/83 = 38.6 % | [28.8, 49.3] | 205 pending | 0 |
| a2rk | 28/83 = 33.7 % | [24.5, 44.4] | 205 pending | 0 |
| a2w | 171/288 = 59.4 % | [53.6, 64.9] | 0 pending | 1 |
| a3d | 32/83 = 38.6 % | [28.8, 49.3] | 205 pending | 0 |
| a3e | 188/288 = 65.3 % | [59.6, 70.5] | 0 pending | 1 |
| a3h | 18/83 = 21.7 % | [14.2, 31.7] | 205 pending | 0 |
| a3p | 33/83 = 39.8 % | [29.9, 50.5] | 205 pending | 0 |
| t35b | 38/75 = 50.7 % | [39.6, 61.7] | 0 pending of the 75 face cells (dev validation of the post-hoc variant) | 0 |
| t35c | 172/288 = 59.7 % | [54.0, 65.2] | 0 pending | 1 |
| t35d | 119/224 = 53.1 % | [46.6, 59.6] | 64 pending | 1 |
| w35 | 171/288 = 59.4 % | [53.6, 64.9] | 0 pending | 1 |
| w35gb | 167/288 = 58.0 % | [52.2, 63.5] | 0 pending | 1 |


**Paired a1k vs a1f (smoke, 288 common cells):** a1k 183/288 = 63.5 % vs a1f 171/288 = 59.4 %; Δ +4.2 pp; discordant 30/18; p = 0.111.

| by | level | a1k | a1f | Δ pp |
|---|---|---|---|---|
| stratum | reorientation/face | 27/47 = 57.4 % | 27/47 = 57.4 % | +0.0 |
| stratum | reorientation/yaw | 31/52 = 59.6 % | 30/52 = 57.7 % | +1.9 |
| stratum | repose/face | 17/28 = 60.7 % | 12/28 = 42.9 % | +17.9 |
| stratum | repose/yaw | 8/55 = 14.5 % | 9/55 = 16.4 % | -1.8 |
| stratum | reposition/None | 100/106 = 94.3 % | 93/106 = 87.7 % | +6.6 |
| fixture | block | 19/26 = 73.1 % | 19/26 = 73.1 % | +0.0 |
| fixture | none | 99/144 = 68.8 % | 93/144 = 64.6 % | +4.2 |
| fixture | rail | 3/8 = 37.5 % | 3/8 = 37.5 % | +0.0 |
| fixture | step | 31/54 = 57.4 % | 26/54 = 48.1 % | +9.3 |
| fixture | wall | 31/56 = 55.4 % | 30/56 = 53.6 % | +1.8 |
| tool | 030_fork | 31/48 = 64.6 % | 29/48 = 60.4 % | +4.2 |
| tool | 031_spoon | 35/48 = 72.9 % | 34/48 = 70.8 % | +2.1 |
| tool | 033_spatula | 28/48 = 58.3 % | 29/48 = 60.4 % | -2.1 |
| tool | 042_adjustable_wrench | 33/48 = 68.8 % | 29/48 = 60.4 % | +8.3 |
| tool | 043_phillips_screwdriver | 26/48 = 54.2 % | 25/48 = 52.1 % | +2.1 |
| tool | 048_hammer | 30/48 = 62.5 % | 25/48 = 52.1 % | +10.4 |
| grasp family | A-handle | 34/48 = 70.8 % | 30/48 = 62.5 % | +8.3 |
| grasp family | T-handle | 55/96 = 57.3 % | 49/96 = 51.0 % | +6.2 |
| grasp family | T-head | 42/72 = 58.3 % | 43/72 = 59.7 % | -1.4 |
| grasp family | T-mid | 52/72 = 72.2 % | 49/72 = 68.1 % | +4.2 |
| object | 008_pudding_box | 30/48 = 62.5 % | 30/48 = 62.5 % | +0.0 |
| object | BUNNY_RATTLE | 32/48 = 66.7 % | 29/48 = 60.4 % | +6.2 |
| object | Ecoforms_Plant_Con | 31/48 = 64.6 % | 28/48 = 58.3 % | +6.2 |
| object | Epson_DURABrite_Ul | 39/48 = 81.2 % | 33/48 = 68.8 % | +12.5 |
| object | Markings_Letter_Ho | 23/48 = 47.9 % | 23/48 = 47.9 % | +0.0 |
| object | Wooden_ABC_123_Blo | 28/48 = 58.3 % | 28/48 = 58.3 % | +0.0 |


**a1k skill mechanism (cells where the skill was attempted: 0 of 288; face cells 75):** complete support→rotate→release sequences 0; settled face changes 0; blocker available 0; pivot kinds {}; termination reasons {}.


**Paired a2e vs a1f (smoke, 15 common cells):** a2e 9/15 = 60.0 % vs a1f 8/15 = 53.3 %; Δ +6.7 pp; discordant 1/0; p = 1.000.

| by | level | a2e | a1f | Δ pp |
|---|---|---|---|---|
| stratum | reorientation/face | 4/4 = 100.0 % | 3/4 = 75.0 % | +25.0 |
| stratum | reorientation/yaw | 2/4 = 50.0 % | 2/4 = 50.0 % | +0.0 |
| stratum | repose/yaw | 0/4 = 0.0 % | 0/4 = 0.0 % | +0.0 |
| stratum | reposition/None | 3/3 = 100.0 % | 3/3 = 100.0 % | +0.0 |
| fixture | block | 1/1 = 100.0 % | 1/1 = 100.0 % | +0.0 |
| fixture | none | 4/7 = 57.1 % | 4/7 = 57.1 % | +0.0 |
| fixture | step | 2/3 = 66.7 % | 2/3 = 66.7 % | +0.0 |
| fixture | wall | 2/4 = 50.0 % | 1/4 = 25.0 % | +25.0 |
| tool | 030_fork | 2/3 = 66.7 % | 1/3 = 33.3 % | +33.3 |
| tool | 031_spoon | 1/1 = 100.0 % | 1/1 = 100.0 % | +0.0 |
| tool | 033_spatula | 1/1 = 100.0 % | 1/1 = 100.0 % | +0.0 |
| tool | 042_adjustable_wrench | 1/5 = 20.0 % | 1/5 = 20.0 % | +0.0 |
| tool | 043_phillips_screwdriver | 1/1 = 100.0 % | 1/1 = 100.0 % | +0.0 |
| tool | 048_hammer | 3/4 = 75.0 % | 3/4 = 75.0 % | +0.0 |
| grasp family | A-handle | 2/2 = 100.0 % | 1/2 = 50.0 % | +50.0 |
| grasp family | T-handle | 4/8 = 50.0 % | 4/8 = 50.0 % | +0.0 |
| grasp family | T-mid | 3/5 = 60.0 % | 3/5 = 60.0 % | +0.0 |
| object | 008_pudding_box | 2/4 = 50.0 % | 2/4 = 50.0 % | +0.0 |
| object | BUNNY_RATTLE | 2/4 = 50.0 % | 2/4 = 50.0 % | +0.0 |
| object | Ecoforms_Plant_Con | 1/2 = 50.0 % | 1/2 = 50.0 % | +0.0 |
| object | Epson_DURABrite_Ul | 2/2 = 100.0 % | 2/2 = 100.0 % | +0.0 |
| object | Markings_Letter_Ho | 0/1 = 0.0 % | 0/1 = 0.0 % | +0.0 |
| object | Wooden_ABC_123_Blo | 2/2 = 100.0 % | 1/2 = 50.0 % | +50.0 |


**a2e skill mechanism (cells where the skill was attempted: 0 of 15; face cells 4):** complete support→rotate→release sequences 0; settled face changes 0; blocker available 0; pivot kinds {}; termination reasons {}.


**Paired a2k vs a1f (smoke, 58 common cells):** a2k 19/58 = 32.8 % vs a1f 15/58 = 25.9 %; Δ +6.9 pp; discordant 10/6; p = 0.454.

| by | level | a2k | a1f | Δ pp |
|---|---|---|---|---|
| stratum | repose/face | 12/21 = 57.1 % | 9/21 = 42.9 % | +14.3 |
| stratum | repose/yaw | 7/37 = 18.9 % | 6/37 = 16.2 % | +2.7 |
| fixture | block | 1/4 = 25.0 % | 2/4 = 50.0 % | -25.0 |
| fixture | none | 13/31 = 41.9 % | 10/31 = 32.3 % | +9.7 |
| fixture | rail | 1/2 = 50.0 % | 1/2 = 50.0 % | +0.0 |
| fixture | step | 2/5 = 40.0 % | 0/5 = 0.0 % | +40.0 |
| fixture | wall | 2/16 = 12.5 % | 2/16 = 12.5 % | +0.0 |
| tool | 031_spoon | 5/11 = 45.5 % | 4/11 = 36.4 % | +9.1 |
| tool | 033_spatula | 6/17 = 35.3 % | 5/17 = 29.4 % | +5.9 |
| tool | 043_phillips_screwdriver | 7/18 = 38.9 % | 5/18 = 27.8 % | +11.1 |
| tool | 048_hammer | 1/12 = 8.3 % | 1/12 = 8.3 % | +0.0 |
| grasp family | A-handle | 3/8 = 37.5 % | 2/8 = 25.0 % | +12.5 |
| grasp family | T-handle | 9/25 = 36.0 % | 5/25 = 20.0 % | +16.0 |
| grasp family | T-head | 5/16 = 31.2 % | 5/16 = 31.2 % | +0.0 |
| grasp family | T-mid | 2/9 = 22.2 % | 3/9 = 33.3 % | -11.1 |
| object | 008_pudding_box | 3/6 = 50.0 % | 2/6 = 33.3 % | +16.7 |
| object | BUNNY_RATTLE | 3/10 = 30.0 % | 3/10 = 30.0 % | +0.0 |
| object | Ecoforms_Plant_Con | 2/10 = 20.0 % | 1/10 = 10.0 % | +10.0 |
| object | Epson_DURABrite_Ul | 6/12 = 50.0 % | 6/12 = 50.0 % | +0.0 |
| object | Markings_Letter_Ho | 2/11 = 18.2 % | 0/11 = 0.0 % | +18.2 |
| object | Wooden_ABC_123_Blo | 3/9 = 33.3 % | 3/9 = 33.3 % | +0.0 |


**a2k skill mechanism (cells where the skill was attempted: 0 of 58; face cells 21):** complete support→rotate→release sequences 0; settled face changes 0; blocker available 0; pivot kinds {}; termination reasons {}.


**Paired a2k_bug vs a1f (smoke, 83 common cells):** a2k_bug 32/83 = 38.6 % vs a1f 21/83 = 25.3 %; Δ +13.3 pp; discordant 17/6; p = 0.035.

| by | level | a2k_bug | a1f | Δ pp |
|---|---|---|---|---|
| stratum | repose/face | 22/28 = 78.6 % | 12/28 = 42.9 % | +35.7 |
| stratum | repose/yaw | 10/55 = 18.2 % | 9/55 = 16.4 % | +1.8 |
| fixture | block | 1/6 = 16.7 % | 2/6 = 33.3 % | -16.7 |
| fixture | none | 23/45 = 51.1 % | 14/45 = 31.1 % | +20.0 |
| fixture | rail | 1/2 = 50.0 % | 1/2 = 50.0 % | +0.0 |
| fixture | step | 1/6 = 16.7 % | 0/6 = 0.0 % | +16.7 |
| fixture | wall | 6/24 = 25.0 % | 4/24 = 16.7 % | +8.3 |
| tool | 030_fork | 6/14 = 42.9 % | 4/14 = 28.6 % | +14.3 |
| tool | 031_spoon | 7/11 = 63.6 % | 4/11 = 36.4 % | +27.3 |
| tool | 033_spatula | 4/17 = 23.5 % | 5/17 = 29.4 % | -5.9 |
| tool | 042_adjustable_wrench | 4/11 = 36.4 % | 2/11 = 18.2 % | +18.2 |
| tool | 043_phillips_screwdriver | 10/18 = 55.6 % | 5/18 = 27.8 % | +27.8 |
| tool | 048_hammer | 1/12 = 8.3 % | 1/12 = 8.3 % | +0.0 |
| grasp family | A-handle | 6/10 = 60.0 % | 2/10 = 20.0 % | +40.0 |
| grasp family | T-handle | 10/34 = 29.4 % | 7/34 = 20.6 % | +8.8 |
| grasp family | T-head | 9/25 = 36.0 % | 9/25 = 36.0 % | +0.0 |
| grasp family | T-mid | 7/14 = 50.0 % | 3/14 = 21.4 % | +28.6 |
| object | 008_pudding_box | 4/9 = 44.4 % | 3/9 = 33.3 % | +11.1 |
| object | BUNNY_RATTLE | 3/13 = 23.1 % | 4/13 = 30.8 % | -7.7 |
| object | Ecoforms_Plant_Con | 5/16 = 31.2 % | 2/16 = 12.5 % | +18.8 |
| object | Epson_DURABrite_Ul | 13/17 = 76.5 % | 8/17 = 47.1 % | +29.4 |
| object | Markings_Letter_Ho | 2/14 = 14.3 % | 0/14 = 0.0 % | +14.3 |
| object | Wooden_ABC_123_Blo | 5/14 = 35.7 % | 4/14 = 28.6 % | +7.1 |


**a2k_bug skill mechanism (cells where the skill was attempted: 0 of 83; face cells 28):** complete support→rotate→release sequences 0; settled face changes 0; blocker available 0; pivot kinds {}; termination reasons {}.


**Paired a2p vs a1f (smoke, 83 common cells):** a2p 20/83 = 24.1 % vs a1f 21/83 = 25.3 %; Δ -1.2 pp; discordant 6/7; p = 1.000.

| by | level | a2p | a1f | Δ pp |
|---|---|---|---|---|
| stratum | repose/face | 12/28 = 42.9 % | 12/28 = 42.9 % | +0.0 |
| stratum | repose/yaw | 8/55 = 14.5 % | 9/55 = 16.4 % | -1.8 |
| fixture | block | 1/6 = 16.7 % | 2/6 = 33.3 % | -16.7 |
| fixture | none | 14/45 = 31.1 % | 14/45 = 31.1 % | +0.0 |
| fixture | rail | 1/2 = 50.0 % | 1/2 = 50.0 % | +0.0 |
| fixture | step | 0/6 = 0.0 % | 0/6 = 0.0 % | +0.0 |
| fixture | wall | 4/24 = 16.7 % | 4/24 = 16.7 % | +0.0 |
| tool | 030_fork | 4/14 = 28.6 % | 4/14 = 28.6 % | +0.0 |
| tool | 031_spoon | 3/11 = 27.3 % | 4/11 = 36.4 % | -9.1 |
| tool | 033_spatula | 4/17 = 23.5 % | 5/17 = 29.4 % | -5.9 |
| tool | 042_adjustable_wrench | 2/11 = 18.2 % | 2/11 = 18.2 % | +0.0 |
| tool | 043_phillips_screwdriver | 6/18 = 33.3 % | 5/18 = 27.8 % | +5.6 |
| tool | 048_hammer | 1/12 = 8.3 % | 1/12 = 8.3 % | +0.0 |
| grasp family | A-handle | 2/10 = 20.0 % | 2/10 = 20.0 % | +0.0 |
| grasp family | T-handle | 7/34 = 20.6 % | 7/34 = 20.6 % | +0.0 |
| grasp family | T-head | 8/25 = 32.0 % | 9/25 = 36.0 % | -4.0 |
| grasp family | T-mid | 3/14 = 21.4 % | 3/14 = 21.4 % | +0.0 |
| object | 008_pudding_box | 2/9 = 22.2 % | 3/9 = 33.3 % | -11.1 |
| object | BUNNY_RATTLE | 3/13 = 23.1 % | 4/13 = 30.8 % | -7.7 |
| object | Ecoforms_Plant_Con | 3/16 = 18.8 % | 2/16 = 12.5 % | +6.2 |
| object | Epson_DURABrite_Ul | 11/17 = 64.7 % | 8/17 = 47.1 % | +17.6 |
| object | Markings_Letter_Ho | 0/14 = 0.0 % | 0/14 = 0.0 % | +0.0 |
| object | Wooden_ABC_123_Blo | 1/14 = 7.1 % | 4/14 = 28.6 % | -21.4 |


**a2p skill mechanism (cells where the skill was attempted: 0 of 83; face cells 28):** complete support→rotate→release sequences 0; settled face changes 0; blocker available 0; pivot kinds {}; termination reasons {}.


**Paired a2r vs a1f (smoke, 83 common cells):** a2r 32/83 = 38.6 % vs a1f 21/83 = 25.3 %; Δ +13.3 pp; discordant 17/6; p = 0.035.

| by | level | a2r | a1f | Δ pp |
|---|---|---|---|---|
| stratum | repose/face | 22/28 = 78.6 % | 12/28 = 42.9 % | +35.7 |
| stratum | repose/yaw | 10/55 = 18.2 % | 9/55 = 16.4 % | +1.8 |
| fixture | block | 1/6 = 16.7 % | 2/6 = 33.3 % | -16.7 |
| fixture | none | 23/45 = 51.1 % | 14/45 = 31.1 % | +20.0 |
| fixture | rail | 1/2 = 50.0 % | 1/2 = 50.0 % | +0.0 |
| fixture | step | 1/6 = 16.7 % | 0/6 = 0.0 % | +16.7 |
| fixture | wall | 6/24 = 25.0 % | 4/24 = 16.7 % | +8.3 |
| tool | 030_fork | 6/14 = 42.9 % | 4/14 = 28.6 % | +14.3 |
| tool | 031_spoon | 7/11 = 63.6 % | 4/11 = 36.4 % | +27.3 |
| tool | 033_spatula | 4/17 = 23.5 % | 5/17 = 29.4 % | -5.9 |
| tool | 042_adjustable_wrench | 4/11 = 36.4 % | 2/11 = 18.2 % | +18.2 |
| tool | 043_phillips_screwdriver | 10/18 = 55.6 % | 5/18 = 27.8 % | +27.8 |
| tool | 048_hammer | 1/12 = 8.3 % | 1/12 = 8.3 % | +0.0 |
| grasp family | A-handle | 6/10 = 60.0 % | 2/10 = 20.0 % | +40.0 |
| grasp family | T-handle | 10/34 = 29.4 % | 7/34 = 20.6 % | +8.8 |
| grasp family | T-head | 9/25 = 36.0 % | 9/25 = 36.0 % | +0.0 |
| grasp family | T-mid | 7/14 = 50.0 % | 3/14 = 21.4 % | +28.6 |
| object | 008_pudding_box | 4/9 = 44.4 % | 3/9 = 33.3 % | +11.1 |
| object | BUNNY_RATTLE | 3/13 = 23.1 % | 4/13 = 30.8 % | -7.7 |
| object | Ecoforms_Plant_Con | 5/16 = 31.2 % | 2/16 = 12.5 % | +18.8 |
| object | Epson_DURABrite_Ul | 13/17 = 76.5 % | 8/17 = 47.1 % | +29.4 |
| object | Markings_Letter_Ho | 2/14 = 14.3 % | 0/14 = 0.0 % | +14.3 |
| object | Wooden_ABC_123_Blo | 5/14 = 35.7 % | 4/14 = 28.6 % | +7.1 |


**a2r skill mechanism (cells where the skill was attempted: 0 of 83; face cells 28):** complete support→rotate→release sequences 0; settled face changes 0; blocker available 0; pivot kinds {}; termination reasons {}.


**Paired a2rk vs a1f (smoke, 83 common cells):** a2rk 28/83 = 33.7 % vs a1f 21/83 = 25.3 %; Δ +8.4 pp; discordant 13/6; p = 0.167.

| by | level | a2rk | a1f | Δ pp |
|---|---|---|---|---|
| stratum | repose/face | 18/28 = 64.3 % | 12/28 = 42.9 % | +21.4 |
| stratum | repose/yaw | 10/55 = 18.2 % | 9/55 = 16.4 % | +1.8 |
| fixture | block | 2/6 = 33.3 % | 2/6 = 33.3 % | +0.0 |
| fixture | none | 20/45 = 44.4 % | 14/45 = 31.1 % | +13.3 |
| fixture | rail | 1/2 = 50.0 % | 1/2 = 50.0 % | +0.0 |
| fixture | step | 2/6 = 33.3 % | 0/6 = 0.0 % | +33.3 |
| fixture | wall | 3/24 = 12.5 % | 4/24 = 16.7 % | -4.2 |
| tool | 030_fork | 6/14 = 42.9 % | 4/14 = 28.6 % | +14.3 |
| tool | 031_spoon | 6/11 = 54.5 % | 4/11 = 36.4 % | +18.2 |
| tool | 033_spatula | 2/17 = 11.8 % | 5/17 = 29.4 % | -17.6 |
| tool | 042_adjustable_wrench | 5/11 = 45.5 % | 2/11 = 18.2 % | +27.3 |
| tool | 043_phillips_screwdriver | 7/18 = 38.9 % | 5/18 = 27.8 % | +11.1 |
| tool | 048_hammer | 2/12 = 16.7 % | 1/12 = 8.3 % | +8.3 |
| grasp family | A-handle | 5/10 = 50.0 % | 2/10 = 20.0 % | +30.0 |
| grasp family | T-handle | 10/34 = 29.4 % | 7/34 = 20.6 % | +8.8 |
| grasp family | T-head | 9/25 = 36.0 % | 9/25 = 36.0 % | +0.0 |
| grasp family | T-mid | 4/14 = 28.6 % | 3/14 = 21.4 % | +7.1 |
| object | 008_pudding_box | 4/9 = 44.4 % | 3/9 = 33.3 % | +11.1 |
| object | BUNNY_RATTLE | 4/13 = 30.8 % | 4/13 = 30.8 % | +0.0 |
| object | Ecoforms_Plant_Con | 2/16 = 12.5 % | 2/16 = 12.5 % | +0.0 |
| object | Epson_DURABrite_Ul | 11/17 = 64.7 % | 8/17 = 47.1 % | +17.6 |
| object | Markings_Letter_Ho | 3/14 = 21.4 % | 0/14 = 0.0 % | +21.4 |
| object | Wooden_ABC_123_Blo | 4/14 = 28.6 % | 4/14 = 28.6 % | +0.0 |


**a2rk skill mechanism (cells where the skill was attempted: 0 of 83; face cells 28):** complete support→rotate→release sequences 0; settled face changes 0; blocker available 0; pivot kinds {}; termination reasons {}.


**Paired a2w vs a1f (smoke, 288 common cells):** a2w 171/288 = 59.4 % vs a1f 171/288 = 59.4 %; Δ +0.0 pp; discordant 0/0; p = 1.000.

| by | level | a2w | a1f | Δ pp |
|---|---|---|---|---|
| stratum | reorientation/face | 27/47 = 57.4 % | 27/47 = 57.4 % | +0.0 |
| stratum | reorientation/yaw | 30/52 = 57.7 % | 30/52 = 57.7 % | +0.0 |
| stratum | repose/face | 12/28 = 42.9 % | 12/28 = 42.9 % | +0.0 |
| stratum | repose/yaw | 9/55 = 16.4 % | 9/55 = 16.4 % | +0.0 |
| stratum | reposition/None | 93/106 = 87.7 % | 93/106 = 87.7 % | +0.0 |
| fixture | block | 19/26 = 73.1 % | 19/26 = 73.1 % | +0.0 |
| fixture | none | 93/144 = 64.6 % | 93/144 = 64.6 % | +0.0 |
| fixture | rail | 3/8 = 37.5 % | 3/8 = 37.5 % | +0.0 |
| fixture | step | 26/54 = 48.1 % | 26/54 = 48.1 % | +0.0 |
| fixture | wall | 30/56 = 53.6 % | 30/56 = 53.6 % | +0.0 |
| tool | 030_fork | 29/48 = 60.4 % | 29/48 = 60.4 % | +0.0 |
| tool | 031_spoon | 34/48 = 70.8 % | 34/48 = 70.8 % | +0.0 |
| tool | 033_spatula | 29/48 = 60.4 % | 29/48 = 60.4 % | +0.0 |
| tool | 042_adjustable_wrench | 29/48 = 60.4 % | 29/48 = 60.4 % | +0.0 |
| tool | 043_phillips_screwdriver | 25/48 = 52.1 % | 25/48 = 52.1 % | +0.0 |
| tool | 048_hammer | 25/48 = 52.1 % | 25/48 = 52.1 % | +0.0 |
| grasp family | A-handle | 30/48 = 62.5 % | 30/48 = 62.5 % | +0.0 |
| grasp family | T-handle | 49/96 = 51.0 % | 49/96 = 51.0 % | +0.0 |
| grasp family | T-head | 43/72 = 59.7 % | 43/72 = 59.7 % | +0.0 |
| grasp family | T-mid | 49/72 = 68.1 % | 49/72 = 68.1 % | +0.0 |
| object | 008_pudding_box | 30/48 = 62.5 % | 30/48 = 62.5 % | +0.0 |
| object | BUNNY_RATTLE | 29/48 = 60.4 % | 29/48 = 60.4 % | +0.0 |
| object | Ecoforms_Plant_Con | 28/48 = 58.3 % | 28/48 = 58.3 % | +0.0 |
| object | Epson_DURABrite_Ul | 33/48 = 68.8 % | 33/48 = 68.8 % | +0.0 |
| object | Markings_Letter_Ho | 23/48 = 47.9 % | 23/48 = 47.9 % | +0.0 |
| object | Wooden_ABC_123_Blo | 28/48 = 58.3 % | 28/48 = 58.3 % | +0.0 |


**a2w skill mechanism (cells where the skill was attempted: 0 of 288; face cells 75):** complete support→rotate→release sequences 0; settled face changes 0; blocker available 0; pivot kinds {}; termination reasons {}.


**Paired a3d vs a1f (smoke, 83 common cells):** a3d 32/83 = 38.6 % vs a1f 21/83 = 25.3 %; Δ +13.3 pp; discordant 14/3; p = 0.013.

| by | level | a3d | a1f | Δ pp |
|---|---|---|---|---|
| stratum | repose/face | 19/28 = 67.9 % | 12/28 = 42.9 % | +25.0 |
| stratum | repose/yaw | 13/55 = 23.6 % | 9/55 = 16.4 % | +7.3 |
| fixture | block | 2/6 = 33.3 % | 2/6 = 33.3 % | +0.0 |
| fixture | none | 22/45 = 48.9 % | 14/45 = 31.1 % | +17.8 |
| fixture | rail | 1/2 = 50.0 % | 1/2 = 50.0 % | +0.0 |
| fixture | step | 3/6 = 50.0 % | 0/6 = 0.0 % | +50.0 |
| fixture | wall | 4/24 = 16.7 % | 4/24 = 16.7 % | +0.0 |
| tool | 030_fork | 6/14 = 42.9 % | 4/14 = 28.6 % | +14.3 |
| tool | 031_spoon | 8/11 = 72.7 % | 4/11 = 36.4 % | +36.4 |
| tool | 033_spatula | 3/17 = 17.6 % | 5/17 = 29.4 % | -11.8 |
| tool | 042_adjustable_wrench | 4/11 = 36.4 % | 2/11 = 18.2 % | +18.2 |
| tool | 043_phillips_screwdriver | 9/18 = 50.0 % | 5/18 = 27.8 % | +22.2 |
| tool | 048_hammer | 2/12 = 16.7 % | 1/12 = 8.3 % | +8.3 |
| grasp family | A-handle | 5/10 = 50.0 % | 2/10 = 20.0 % | +30.0 |
| grasp family | T-handle | 12/34 = 35.3 % | 7/34 = 20.6 % | +14.7 |
| grasp family | T-head | 11/25 = 44.0 % | 9/25 = 36.0 % | +8.0 |
| grasp family | T-mid | 4/14 = 28.6 % | 3/14 = 21.4 % | +7.1 |
| object | 008_pudding_box | 6/9 = 66.7 % | 3/9 = 33.3 % | +33.3 |
| object | BUNNY_RATTLE | 5/13 = 38.5 % | 4/13 = 30.8 % | +7.7 |
| object | Ecoforms_Plant_Con | 2/16 = 12.5 % | 2/16 = 12.5 % | +0.0 |
| object | Epson_DURABrite_Ul | 11/17 = 64.7 % | 8/17 = 47.1 % | +17.6 |
| object | Markings_Letter_Ho | 4/14 = 28.6 % | 0/14 = 0.0 % | +28.6 |
| object | Wooden_ABC_123_Blo | 4/14 = 28.6 % | 4/14 = 28.6 % | +0.0 |


**a3d skill mechanism (cells where the skill was attempted: 0 of 83; face cells 28):** complete support→rotate→release sequences 0; settled face changes 0; blocker available 0; pivot kinds {}; termination reasons {}.


**Paired a3e vs a1f (smoke, 288 common cells):** a3e 188/288 = 65.3 % vs a1f 171/288 = 59.4 %; Δ +5.9 pp; discordant 35/18; p = 0.027.

| by | level | a3e | a1f | Δ pp |
|---|---|---|---|---|
| stratum | reorientation/face | 26/47 = 55.3 % | 27/47 = 57.4 % | -2.1 |
| stratum | reorientation/yaw | 31/52 = 59.6 % | 30/52 = 57.7 % | +1.9 |
| stratum | repose/face | 19/28 = 67.9 % | 12/28 = 42.9 % | +25.0 |
| stratum | repose/yaw | 11/55 = 20.0 % | 9/55 = 16.4 % | +3.6 |
| stratum | reposition/None | 101/106 = 95.3 % | 93/106 = 87.7 % | +7.5 |
| fixture | block | 21/26 = 80.8 % | 19/26 = 73.1 % | +7.7 |
| fixture | none | 101/144 = 70.1 % | 93/144 = 64.6 % | +5.6 |
| fixture | rail | 3/8 = 37.5 % | 3/8 = 37.5 % | +0.0 |
| fixture | step | 33/54 = 61.1 % | 26/54 = 48.1 % | +13.0 |
| fixture | wall | 30/56 = 53.6 % | 30/56 = 53.6 % | +0.0 |
| tool | 030_fork | 32/48 = 66.7 % | 29/48 = 60.4 % | +6.2 |
| tool | 031_spoon | 37/48 = 77.1 % | 34/48 = 70.8 % | +6.2 |
| tool | 033_spatula | 29/48 = 60.4 % | 29/48 = 60.4 % | +0.0 |
| tool | 042_adjustable_wrench | 35/48 = 72.9 % | 29/48 = 60.4 % | +12.5 |
| tool | 043_phillips_screwdriver | 25/48 = 52.1 % | 25/48 = 52.1 % | +0.0 |
| tool | 048_hammer | 30/48 = 62.5 % | 25/48 = 52.1 % | +10.4 |
| grasp family | A-handle | 35/48 = 72.9 % | 30/48 = 62.5 % | +10.4 |
| grasp family | T-handle | 57/96 = 59.4 % | 49/96 = 51.0 % | +8.3 |
| grasp family | T-head | 44/72 = 61.1 % | 43/72 = 59.7 % | +1.4 |
| grasp family | T-mid | 52/72 = 72.2 % | 49/72 = 68.1 % | +4.2 |
| object | 008_pudding_box | 32/48 = 66.7 % | 30/48 = 62.5 % | +4.2 |
| object | BUNNY_RATTLE | 31/48 = 64.6 % | 29/48 = 60.4 % | +4.2 |
| object | Ecoforms_Plant_Con | 30/48 = 62.5 % | 28/48 = 58.3 % | +4.2 |
| object | Epson_DURABrite_Ul | 39/48 = 81.2 % | 33/48 = 68.8 % | +12.5 |
| object | Markings_Letter_Ho | 25/48 = 52.1 % | 23/48 = 47.9 % | +4.2 |
| object | Wooden_ABC_123_Blo | 31/48 = 64.6 % | 28/48 = 58.3 % | +6.2 |


**a3e skill mechanism (cells where the skill was attempted: 0 of 288; face cells 75):** complete support→rotate→release sequences 0; settled face changes 0; blocker available 0; pivot kinds {}; termination reasons {}.


**Paired a3h vs a1f (smoke, 83 common cells):** a3h 18/83 = 21.7 % vs a1f 21/83 = 25.3 %; Δ -3.6 pp; discordant 7/10; p = 0.629.

| by | level | a3h | a1f | Δ pp |
|---|---|---|---|---|
| stratum | repose/face | 18/28 = 64.3 % | 12/28 = 42.9 % | +21.4 |
| stratum | repose/yaw | 0/55 = 0.0 % | 9/55 = 16.4 % | -16.4 |
| fixture | block | 2/6 = 33.3 % | 2/6 = 33.3 % | +0.0 |
| fixture | none | 15/45 = 33.3 % | 14/45 = 31.1 % | +2.2 |
| fixture | rail | 0/2 = 0.0 % | 1/2 = 50.0 % | -50.0 |
| fixture | step | 0/6 = 0.0 % | 0/6 = 0.0 % | +0.0 |
| fixture | wall | 1/24 = 4.2 % | 4/24 = 16.7 % | -12.5 |
| tool | 030_fork | 3/14 = 21.4 % | 4/14 = 28.6 % | -7.1 |
| tool | 031_spoon | 4/11 = 36.4 % | 4/11 = 36.4 % | +0.0 |
| tool | 033_spatula | 2/17 = 11.8 % | 5/17 = 29.4 % | -17.6 |
| tool | 042_adjustable_wrench | 2/11 = 18.2 % | 2/11 = 18.2 % | +0.0 |
| tool | 043_phillips_screwdriver | 7/18 = 38.9 % | 5/18 = 27.8 % | +11.1 |
| tool | 048_hammer | 0/12 = 0.0 % | 1/12 = 8.3 % | -8.3 |
| grasp family | A-handle | 4/10 = 40.0 % | 2/10 = 20.0 % | +20.0 |
| grasp family | T-handle | 6/34 = 17.6 % | 7/34 = 20.6 % | -2.9 |
| grasp family | T-head | 5/25 = 20.0 % | 9/25 = 36.0 % | -16.0 |
| grasp family | T-mid | 3/14 = 21.4 % | 3/14 = 21.4 % | +0.0 |
| object | 008_pudding_box | 3/9 = 33.3 % | 3/9 = 33.3 % | +0.0 |
| object | BUNNY_RATTLE | 0/13 = 0.0 % | 4/13 = 30.8 % | -30.8 |
| object | Ecoforms_Plant_Con | 0/16 = 0.0 % | 2/16 = 12.5 % | -12.5 |
| object | Epson_DURABrite_Ul | 11/17 = 64.7 % | 8/17 = 47.1 % | +17.6 |
| object | Markings_Letter_Ho | 0/14 = 0.0 % | 0/14 = 0.0 % | +0.0 |
| object | Wooden_ABC_123_Blo | 4/14 = 28.6 % | 4/14 = 28.6 % | +0.0 |


**a3h skill mechanism (cells where the skill was attempted: 0 of 83; face cells 28):** complete support→rotate→release sequences 0; settled face changes 0; blocker available 0; pivot kinds {}; termination reasons {}.


**Paired a3p vs a1f (smoke, 83 common cells):** a3p 33/83 = 39.8 % vs a1f 21/83 = 25.3 %; Δ +14.5 pp; discordant 18/6; p = 0.023.

| by | level | a3p | a1f | Δ pp |
|---|---|---|---|---|
| stratum | repose/face | 20/28 = 71.4 % | 12/28 = 42.9 % | +28.6 |
| stratum | repose/yaw | 13/55 = 23.6 % | 9/55 = 16.4 % | +7.3 |
| fixture | block | 1/6 = 16.7 % | 2/6 = 33.3 % | -16.7 |
| fixture | none | 21/45 = 46.7 % | 14/45 = 31.1 % | +15.6 |
| fixture | rail | 0/2 = 0.0 % | 1/2 = 50.0 % | -50.0 |
| fixture | step | 4/6 = 66.7 % | 0/6 = 0.0 % | +66.7 |
| fixture | wall | 7/24 = 29.2 % | 4/24 = 16.7 % | +12.5 |
| tool | 030_fork | 5/14 = 35.7 % | 4/14 = 28.6 % | +7.1 |
| tool | 031_spoon | 5/11 = 45.5 % | 4/11 = 36.4 % | +9.1 |
| tool | 033_spatula | 4/17 = 23.5 % | 5/17 = 29.4 % | -5.9 |
| tool | 042_adjustable_wrench | 3/11 = 27.3 % | 2/11 = 18.2 % | +9.1 |
| tool | 043_phillips_screwdriver | 13/18 = 72.2 % | 5/18 = 27.8 % | +44.4 |
| tool | 048_hammer | 3/12 = 25.0 % | 1/12 = 8.3 % | +16.7 |
| grasp family | A-handle | 4/10 = 40.0 % | 2/10 = 20.0 % | +20.0 |
| grasp family | T-handle | 11/34 = 32.4 % | 7/34 = 20.6 % | +11.8 |
| grasp family | T-head | 12/25 = 48.0 % | 9/25 = 36.0 % | +12.0 |
| grasp family | T-mid | 6/14 = 42.9 % | 3/14 = 21.4 % | +21.4 |
| object | 008_pudding_box | 4/9 = 44.4 % | 3/9 = 33.3 % | +11.1 |
| object | BUNNY_RATTLE | 6/13 = 46.2 % | 4/13 = 30.8 % | +15.4 |
| object | Ecoforms_Plant_Con | 4/16 = 25.0 % | 2/16 = 12.5 % | +12.5 |
| object | Epson_DURABrite_Ul | 11/17 = 64.7 % | 8/17 = 47.1 % | +17.6 |
| object | Markings_Letter_Ho | 4/14 = 28.6 % | 0/14 = 0.0 % | +28.6 |
| object | Wooden_ABC_123_Blo | 4/14 = 28.6 % | 4/14 = 28.6 % | +0.0 |


**a3p skill mechanism (cells where the skill was attempted: 0 of 83; face cells 28):** complete support→rotate→release sequences 0; settled face changes 0; blocker available 0; pivot kinds {}; termination reasons {}.


**Paired t35b vs a1f (smoke, 75 common cells):** t35b 38/75 = 50.7 % vs a1f 39/75 = 52.0 %; Δ -1.3 pp; discordant 10/11; p = 1.000.

| by | level | t35b | a1f | Δ pp |
|---|---|---|---|---|
| stratum | reorientation/face | 21/47 = 44.7 % | 27/47 = 57.4 % | -12.8 |
| stratum | repose/face | 17/28 = 60.7 % | 12/28 = 42.9 % | +17.9 |
| fixture | block | 4/6 = 66.7 % | 5/6 = 83.3 % | -16.7 |
| fixture | none | 21/34 = 61.8 % | 18/34 = 52.9 % | +8.8 |
| fixture | rail | 0/2 = 0.0 % | 0/2 = 0.0 % | +0.0 |
| fixture | step | 4/12 = 33.3 % | 4/12 = 33.3 % | +0.0 |
| fixture | wall | 9/21 = 42.9 % | 12/21 = 57.1 % | -14.3 |
| tool | 030_fork | 5/16 = 31.2 % | 8/16 = 50.0 % | -18.8 |
| tool | 031_spoon | 6/13 = 46.2 % | 7/13 = 53.8 % | -7.7 |
| tool | 033_spatula | 3/4 = 75.0 % | 2/4 = 50.0 % | +25.0 |
| tool | 042_adjustable_wrench | 4/6 = 66.7 % | 2/6 = 33.3 % | +33.3 |
| tool | 043_phillips_screwdriver | 18/31 = 58.1 % | 17/31 = 54.8 % | +3.2 |
| tool | 048_hammer | 2/5 = 40.0 % | 3/5 = 60.0 % | -20.0 |
| grasp family | A-handle | 11/18 = 61.1 % | 7/18 = 38.9 % | +22.2 |
| grasp family | T-handle | 9/23 = 39.1 % | 12/23 = 52.2 % | -13.0 |
| grasp family | T-head | 8/16 = 50.0 % | 9/16 = 56.2 % | -6.2 |
| grasp family | T-mid | 10/18 = 55.6 % | 11/18 = 61.1 % | -5.6 |
| object | 008_pudding_box | 6/6 = 100.0 % | 5/6 = 83.3 % | +16.7 |
| object | BUNNY_RATTLE | 5/11 = 45.5 % | 4/11 = 36.4 % | +9.1 |
| object | Ecoforms_Plant_Con | 3/16 = 18.8 % | 8/16 = 50.0 % | -31.2 |
| object | Epson_DURABrite_Ul | 13/16 = 81.2 % | 9/16 = 56.2 % | +25.0 |
| object | Markings_Letter_Ho | 4/16 = 25.0 % | 5/16 = 31.2 % | -6.2 |
| object | Wooden_ABC_123_Blo | 7/10 = 70.0 % | 8/10 = 80.0 % | -10.0 |


**t35b skill mechanism (cells where the skill was attempted: 75 of 75; face cells 75):** complete support→rotate→release sequences 32; settled face changes 18; blocker available 4; pivot kinds {'table_edge': 73, 'fixture': 2}; termination reasons {'none': 33, 'face_changed': 18, 'rotate_timeout': 12, 'stalled_unrecovered': 4, 'recovery_failed': 3, 'navigate_timeout': 2, 'contact_lost_unrecovered': 2, 'no_tool_contact': 1}.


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


**Paired w35 vs a1f (smoke, 288 common cells):** w35 171/288 = 59.4 % vs a1f 171/288 = 59.4 %; Δ +0.0 pp; discordant 26/26; p = 1.000.

| by | level | w35 | a1f | Δ pp |
|---|---|---|---|---|
| stratum | reorientation/face | 24/47 = 51.1 % | 27/47 = 57.4 % | -6.4 |
| stratum | reorientation/yaw | 34/52 = 65.4 % | 30/52 = 57.7 % | +7.7 |
| stratum | repose/face | 9/28 = 32.1 % | 12/28 = 42.9 % | -10.7 |
| stratum | repose/yaw | 9/55 = 16.4 % | 9/55 = 16.4 % | +0.0 |
| stratum | reposition/None | 95/106 = 89.6 % | 93/106 = 87.7 % | +1.9 |
| fixture | block | 18/26 = 69.2 % | 19/26 = 73.1 % | -3.8 |
| fixture | none | 95/144 = 66.0 % | 93/144 = 64.6 % | +1.4 |
| fixture | rail | 2/8 = 25.0 % | 3/8 = 37.5 % | -12.5 |
| fixture | step | 32/54 = 59.3 % | 26/54 = 48.1 % | +11.1 |
| fixture | wall | 24/56 = 42.9 % | 30/56 = 53.6 % | -10.7 |
| tool | 030_fork | 28/48 = 58.3 % | 29/48 = 60.4 % | -2.1 |
| tool | 031_spoon | 35/48 = 72.9 % | 34/48 = 70.8 % | +2.1 |
| tool | 033_spatula | 29/48 = 60.4 % | 29/48 = 60.4 % | +0.0 |
| tool | 042_adjustable_wrench | 32/48 = 66.7 % | 29/48 = 60.4 % | +6.2 |
| tool | 043_phillips_screwdriver | 20/48 = 41.7 % | 25/48 = 52.1 % | -10.4 |
| tool | 048_hammer | 27/48 = 56.2 % | 25/48 = 52.1 % | +4.2 |
| grasp family | A-handle | 31/48 = 64.6 % | 30/48 = 62.5 % | +2.1 |
| grasp family | T-handle | 52/96 = 54.2 % | 49/96 = 51.0 % | +3.1 |
| grasp family | T-head | 41/72 = 56.9 % | 43/72 = 59.7 % | -2.8 |
| grasp family | T-mid | 47/72 = 65.3 % | 49/72 = 68.1 % | -2.8 |
| object | 008_pudding_box | 32/48 = 66.7 % | 30/48 = 62.5 % | +4.2 |
| object | BUNNY_RATTLE | 25/48 = 52.1 % | 29/48 = 60.4 % | -8.3 |
| object | Ecoforms_Plant_Con | 30/48 = 62.5 % | 28/48 = 58.3 % | +4.2 |
| object | Epson_DURABrite_Ul | 32/48 = 66.7 % | 33/48 = 68.8 % | -2.1 |
| object | Markings_Letter_Ho | 25/48 = 52.1 % | 23/48 = 47.9 % | +4.2 |
| object | Wooden_ABC_123_Blo | 27/48 = 56.2 % | 28/48 = 58.3 % | -2.1 |


**w35 skill mechanism (cells where the skill was attempted: 0 of 288; face cells 75):** complete support→rotate→release sequences 0; settled face changes 0; blocker available 0; pivot kinds {}; termination reasons {}.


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
- smoke a1k vs a1f on 288 common cells: 183/288 = 63.5 % vs 171/288 = 59.4 %, Δ +4.2 pp, discordant 30/18, p = 0.111
- smoke a2e vs a1f on 15 common cells: 9/15 = 60.0 % vs 8/15 = 53.3 %, Δ +6.7 pp, discordant 1/0, p = 1.000
- smoke a2k vs a1f on 58 common cells: 19/58 = 32.8 % vs 15/58 = 25.9 %, Δ +6.9 pp, discordant 10/6, p = 0.454
- smoke a2k_bug vs a1f on 83 common cells: 32/83 = 38.6 % vs 21/83 = 25.3 %, Δ +13.3 pp, discordant 17/6, p = 0.035
- smoke a2p vs a1f on 83 common cells: 20/83 = 24.1 % vs 21/83 = 25.3 %, Δ -1.2 pp, discordant 6/7, p = 1.000
- smoke a2r vs a1f on 83 common cells: 32/83 = 38.6 % vs 21/83 = 25.3 %, Δ +13.3 pp, discordant 17/6, p = 0.035
- smoke a2rk vs a1f on 83 common cells: 28/83 = 33.7 % vs 21/83 = 25.3 %, Δ +8.4 pp, discordant 13/6, p = 0.167
- smoke a2w vs a1f on 288 common cells: 171/288 = 59.4 % vs 171/288 = 59.4 %, Δ +0.0 pp, discordant 0/0, p = 1.000
- smoke a3d vs a1f on 83 common cells: 32/83 = 38.6 % vs 21/83 = 25.3 %, Δ +13.3 pp, discordant 14/3, p = 0.013
- smoke a3e vs a1f on 288 common cells: 188/288 = 65.3 % vs 171/288 = 59.4 %, Δ +5.9 pp, discordant 35/18, p = 0.027
- smoke a3h vs a1f on 83 common cells: 18/83 = 21.7 % vs 21/83 = 25.3 %, Δ -3.6 pp, discordant 7/10, p = 0.629
- smoke a3p vs a1f on 83 common cells: 33/83 = 39.8 % vs 21/83 = 25.3 %, Δ +14.5 pp, discordant 18/6, p = 0.023
- smoke t35b vs a1f on 75 common cells: 38/75 = 50.7 % vs 39/75 = 52.0 %, Δ -1.3 pp, discordant 10/11, p = 1.000
- smoke t35c vs a1f on 288 common cells: 172/288 = 59.7 % vs 171/288 = 59.4 %, Δ +0.3 pp, discordant 8/7, p = 1.000
- smoke t35d vs a1f on 224 common cells: 119/224 = 53.1 % vs 132/224 = 58.9 %, Δ -5.8 pp, discordant 4/17, p = 0.007
- smoke w35 vs a1f on 288 common cells: 171/288 = 59.4 % vs 171/288 = 59.4 %, Δ +0.0 pp, discordant 26/26, p = 1.000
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
| fixed | 430/654 = 65.7 % | [62.0, 69.3] | 385 pending | 11 | 1 |
| random | 352/654 = 53.8 % | [50.0, 57.6] | 385 pending | 2 | 170 |
| geo | 310/655 = 47.3 % | [43.5, 51.2] | 384 pending | 0 | 1 |
| TG | 359/655 = 54.8 % | [51.0, 58.6] | 384 pending | 0 | 15 |
| T | 5/5 = 100.0 % | [56.6, 100.0] | 1034 pending | 0 | 3 |
| G | 33/93 = 35.5 % | [26.5, 45.6] | 946 pending | 3 | 3 |
| catfix | 3/3 = 100.0 % | [43.8, 100.0] | 1036 pending | 0 | 4 |

- paired TG vs fixed on 654 common tasks: 359/654 = 54.9 % vs 430/654 = 65.7 %, Δ -10.9 pp, discordant 38/109, exact McNemar p = 0.000
- paired TG vs geo on 655 common tasks: 359/655 = 54.8 % vs 310/655 = 47.3 %, Δ +7.5 pp, discordant 92/43, exact McNemar p = 0.000
- paired TG vs random on 654 common tasks: 359/654 = 54.9 % vs 352/654 = 53.8 %, Δ +1.1 pp, discordant 68/61, exact McNemar p = 0.597
- paired geo vs fixed on 654 common tasks: 310/654 = 47.4 % vs 430/654 = 65.7 %, Δ -18.3 pp, discordant 31/151, exact McNemar p = 0.000
- paired random vs fixed on 654 common tasks: 352/654 = 53.8 % vs 430/654 = 65.7 %, Δ -11.9 pp, discordant 34/112, exact McNemar p = 0.000

**Holm correction over H1 (core, t35 vs a1f) and H2 (selection, TG vs fixed):** adjusted p = 0.033 (H1), 0.000 (H2).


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
