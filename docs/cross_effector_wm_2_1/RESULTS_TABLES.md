# Phase 2.1 result tables (generated, commit 1c63920)

## Closed-loop success (SR@30°, 15 trials per cell: yaw90 / yaw180 / flip90)

| policy | 004_sugar_box | 013_apple | 040_large_marker | 030_fork |
|---|---|---|---|---|
| skill_random | 2/15 (0/0/2) | 0/15 (0/0/0) | 0/15 (0/0/0) | 1/15 (0/0/1) |
| skill_template | 3/15 (0/0/3) | 2/15 (1/0/1) | 4/15 (1/0/3) | 2/15 (0/0/2) |
| skill_oracle | 5/15 (0/1/4) | 6/15 (3/0/3) | 5/15 (0/1/4) | 6/15 (1/1/4) |
| skill_p2wm | 0/15 (0/0/0) | 2/15 (0/0/2) | 1/15 (0/0/1) | 1/15 (0/0/1) |
| skill_mid | 1/15 (0/0/1) | 2/15 (0/0/2) | 2/15 (0/0/2) | 1/15 (1/0/0) |
| skill_big | 1/15 (0/0/1) | 2/15 (1/0/1) | 4/15 (2/0/2) | 3/15 (1/0/2) |
| skill_bigc | 0/15 (0/0/0) | 2/15 (1/0/1) | 3/15 (0/0/3) | 5/15 (2/1/2) |
| hyb_p2wm | 3/15 (1/0/2) | 1/15 (1/0/0) | 1/15 (0/0/1) | 1/15 (0/0/1) |
| hyb_mid | 2/15 (0/0/2) | 4/15 (1/0/3) | 4/15 (0/0/4) | 4/15 (2/0/2) |
| hyb_big | 2/15 (1/0/1) | 3/15 (2/0/1) | 3/15 (0/0/3) | 5/15 (1/2/2) |
| hyb_bigc | 2/15 (0/0/2) | 4/15 (2/0/2) | 5/15 (2/1/2) | 5/15 (3/0/2) |
| pa_mean | 1/15 (0/0/1) | 3/15 (1/0/2) | 3/15 (2/0/1) | 3/15 (1/0/2) |
| pa_nopess_noU | 2/15 (0/0/2) | 2/15 (1/0/1) | 3/15 (1/0/2) | 3/15 (1/0/2) |
| pa_hyb_w05 | 2/15 (0/0/2) | 4/15 (1/0/3) | 4/15 (0/0/4) | 4/15 (2/0/2) |
| pa_hyb_w2 | 2/15 (0/0/2) | 4/15 (1/0/3) | 4/15 (0/0/4) | 4/15 (2/0/2) |
| pa_hyb_mean | 3/15 (0/0/3) | 3/15 (1/0/2) | 2/15 (1/0/1) | 4/15 (1/1/2) |
| phase2_play_mpc | not run | not run | 1/15 (0/0/1) | 0/15 (0/0/0) |

## FINAL 30-trial cells (10 held-out starts × 3 goals, 120 actions)

| policy | 004_sugar_box | 013_apple | 040_large_marker | 030_fork | total |
|---|---|---|---|---|---|
| skill_random | 2/30 (0/0/2) | 1/30 (0/0/1) | 1/30 (1/0/0) | 2/30 (0/1/1) | 6/120 |
| skill_template | 5/30 (0/0/5) | 4/30 (2/0/2) | 6/30 (1/0/5) | 4/30 (1/0/3) | 19/120 |
| skill_big | 2/30 (0/0/2) | 5/30 (3/0/2) | 10/30 (4/0/6) | 6/30 (3/0/3) | 23/120 |
| hyb_big | 4/30 (2/0/2) | 5/30 (3/0/2) | 6/30 (1/0/5) | 6/30 (1/2/3) | 21/120 |
| skill_oracle | 7/30 (0/1/6) | 11/30 (5/1/5) | 9/30 (1/1/7) | 9/30 (3/1/5) | 36/120 |

## action-budget ceiling: 200 actions (5 starts × 3 goals)

| policy | 004_sugar_box | 013_apple | 040_large_marker | 030_fork | total |
|---|---|---|---|---|---|
| skill_template | 3/15 (1/0/2) | 4/15 (2/0/2) | 4/15 (1/0/3) | 3/15 (1/0/2) | 14/60 |
| hyb_big | 1/15 (0/0/1) | 8/15 (4/0/4) | 5/15 (2/0/3) | 5/15 (2/1/2) | 19/60 |
| skill_oracle | 6/15 (1/0/5) | 7/15 (4/0/3) | 9/15 (2/2/5) | 9/15 (3/3/3) | 31/60 |

## Zero-shot CONTROL on unseen effectors (15 trials per cell, 120 actions)

| policy | 009_gelatin_box | 057_racquetball | 043_phillips_screwdriver | 007_tuna_fish_can | 037_scissors | total |
|---|---|---|---|---|---|---|
| skill_template | 3/15 | 5/15 | 4/15 | 3/15 | 2/15 | 17/75 |
| skill_bigc | 2/15 | 5/15 | 4/15 | 4/15 | 4/15 | 19/75 |
| hyb_bigc | 3/15 | 4/15 | 6/15 | 4/15 | 3/15 | 20/75 |
| skill_oracle | 1/15 | 3/15 | 5/15 | 1/15 | 5/15 | 15/75 |

### Earlier evaluation versions — v1 planner (before the yaw-oriented primitive mix; generator v3)

| policy | 004_sugar_box | 013_apple | 040_large_marker | 030_fork |
|---|---|---|---|---|
| skill_random | 0/15 | 0/15 | 1/15 | 0/15 |
| skill_template | 3/15 | 2/15 | 3/15 | 1/15 |
| skill_p2wm | 1/15 | 1/15 | 2/15 | 2/15 |
| skill_oracle | 3/15 | 6/15 | 4/15 | 8/15 |
| hyb_p2wm | 3/15 | 2/15 | 2/15 | not run |

### Earlier evaluation versions — v0 (generator before the edge-press fix)

| policy | 004_sugar_box | 013_apple | 040_large_marker | 030_fork |
|---|---|---|---|---|
| skill_random | 0/15 | 1/15 | 0/15 | 0/15 |
| skill_template | 0/15 | 2/15 | 3/15 | 1/15 |
| skill_p2wm | 0/15 | 1/15 | 2/15 | 0/15 |
| skill_oracle | 1/15 | 1/15 | not run | not run |

## Shared models

| model | transitions | members × width | steps | held-out rot° @1/5/10/15 | persistence @5/15 |
|---|---|---|---|---|---|
| p2 | 59171 | 5 × 256 | 1500 | 0.7 / 3.2 / 6.0 / 8.6 | 3.1 / 7.2 |
| big | 150755 | 7 × 384 | 4000 | 0.5 / 2.8 / 5.8 / 9.3 | 4.2 / 12.5 |
| mid | 150755 | 5 × 256 | 4000 | 0.6 / 3.3 / 6.5 / 10.4 | 4.2 / 12.5 |
| bigc | 203744 | 7 × 384 | 1500 | 0.7 / 3.2 / 5.8 / 9.4 | 5.5 / 13.9 |

## Flip recall on the held-out test pass B23 (16-step open-loop, contact-constrained TCP)

| model | windows (flip / no flip) | recall mean traj. | recall majority | any member | FPR | error at flips ° | error no flip ° | persistence at flips ° |
|---|---|---|---|---|---|---|---|---|
| p2 | 145 / 605 | 53 % | 57 % | 82 % | 6 % | 39 | 15 | 59 |
| big | 145 / 605 | 70 % | 68 % | 85 % | 6 % | 33 | 14 | 59 |
| mid | 145 / 605 | 66 % | 64 % | 79 % | 6 % | 35 | 16 | 59 |
| bigc | 145 / 605 | 75 % | 74 % | 88 % | 6 % | 32 | 14 | 59 |

## Play passes (flips per 4 000 ticks; press-drag started / completed / flips)

| effector | Phase 2 | pass A | pass B22 | pass C24 | test B23 |
|---|---|---|---|---|---|
| 004_sugar_box | 16 (91/12/13) | 12 (84/7/7) | 22 (78/7/7) | not run | 12 (82/6/5) |
| 013_apple | 39 (75/28/14) | 21 (46/14/10) | 27 (69/21/10) | not run | 26 (76/22/10) |
| 005_tomato_soup_can | 8 (83/4/5) | 12 (87/5/7) | 28 (82/6/12) | not run | 15 (77/3/6) |
| 031_spoon | 2 (66/4/0) | 7 (77/16/1) | 3 (72/10/0) | not run | 6 (74/11/0) |
| 061_foam_brick | 15 (84/7/9) | 3 (59/0/0) | 9 (80/5/6) | not run | 12 (88/5/6) |
| 017_orange | 36 (78/27/23) | 21 (48/13/9) | 27 (77/25/11) | not run | 31 (66/19/10) |
| 044_flat_screwdriver | 4 (69/4/1) | 7 (69/3/0) | 9 (57/1/2) | not run | 11 (69/5/1) |
| 065-a_cups | 23 (81/9/15) | 13 (48/7/9) | 23 (79/15/17) | not run | 24 (83/13/19) |
| 008_pudding_box | 12 (78/7/7) | 16 (77/10/10) | 19 (81/12/13) | not run | 20 (81/14/14) |
| 056_tennis_ball | 32 (70/25/17) | 13 (37/10/8) | 38 (81/30/17) | not run | 40 (72/26/14) |
| 040_large_marker | 63 (106/63/56) | 49 (102/58/43) | 54 (103/61/47) | not run | 47 (94/41/35) |
| 042_adjustable_wrench | 3 (71/2/0) | 9 (65/6/1) | 11 (72/4/1) | not run | 9 (73/4/0) |
| 010_potted_meat_can | 26 (73/11/14) | 22 (86/15/14) | 17 (71/10/12) | not run | 25 (87/13/14) |
| 015_peach | 25 (75/16/12) | 14 (33/12/8) | 37 (76/30/21) | not run | 41 (80/31/28) |
| 030_fork | 3 (67/2/0) | 7 (63/1/1) | 14 (73/7/3) | not run | 11 (70/4/2) |

## Transfer arms

| position / effector | arm | flips | flips near step | own orientation bins | own contact bins | step events | WM rot° @5 | skill-MPC SR |
|---|---|---|---|---|---|---|---|---|
| 7 044_flat_screwdriver | 2.1 independent | 31 | 2 | 44 % | 435 | 113 | 4.3 | 2/15 |
| 7 044_flat_screwdriver | 2.1 guided_v2 | 33 | 0 | 41 % | 416 | 60 | 3.7 | 3/15 |
| 7 044_flat_screwdriver | P2 independent | 9 | None | 51 % | 530 | 439 | 3.5 | 0/15 |
| 7 044_flat_screwdriver | P2 wm_guided | 6 | None | 50 % | 419 | 162 | 4.8 | 0/15 |
| 7 044_flat_screwdriver | P2 archive_guided | 5 | None | 44 % | 405 | 116 | 3.1 | 0/15 |
| 7 044_flat_screwdriver | P2 full (sequence) | 4 | None | 46 % | 405 | 69 | — | 0/15 |
| 15 030_fork | 2.1 independent | 25 | 0 | 34 % | 368 | 41 | 2.8 | 0/15 |
| 15 030_fork | 2.1 guided_v2 | 19 | 0 | 40 % | 385 | 64 | 2.7 | 1/15 |
| 15 030_fork | P2 independent | 14 | None | 43 % | 503 | 240 | 4.5 | 0/15 |
| 15 030_fork | P2 wm_guided | 10 | None | 44 % | 447 | 190 | 3.8 | 0/15 |
| 15 030_fork | P2 archive_guided | 3 | None | 33 % | 368 | 45 | 3.6 | 0/15 |
| 15 030_fork | P2 full (sequence) | 3 | None | 32 % | 379 | 49 | — | 0/15 |

## Primitive unit tests (closed-loop, starts near the step, 90 ticks)

| primitive / effector | flips / attempts | mean max tilt ° | max force N |
|---|---|---|---|
| press_drag_ycb_004_sugar_box | 6 / 10 | 36 | 158 |
| press_drag_ycb_013_apple | 8 / 10 | 41 | 81 |
| press_drag_ycb_030_fork | 3 / 10 | 23 | 57 |
| step_flip_ycb_013_apple | 0 / 6 | 2 | 75 |
