Generated from the Phase 2 metrics (commit 2dad2b5, status running).

### Knowledge-guided sequence (fixed step, 4 000 ticks per effector)

| # | effector | family | flips | own orientation bins | own contact bins | own step events | contact ticks | MPC SR@30° (play-proposal) |
|---|---|---|---|---|---|---|---|---|
| 1 | 004_sugar_box | box | 16 | 31 % | 592 | 242 | 59 % | not run |
| 2 | 013_apple | round | 39 | 47 % | 570 | 230 | 31 % | not run |
| 3 | 005_tomato_soup_can | cylinder | 8 | 33 % | 464 | 53 | 39 % | 0/15 |
| 4 | 031_spoon | elongated | 2 | 41 % | 439 | 135 | 49 % | not run |
| 5 | 061_foam_brick | box | 15 | 47 % | 537 | 179 | 38 % | not run |
| 6 | 017_orange | round | 36 | 49 % | 480 | 99 | 29 % | not run |
| 7 | 044_flat_screwdriver | elongated | 4 | 46 % | 405 | 69 | 48 % | 0/15 |
| 8 | 065-a_cups | irregular | 23 | 41 % | 461 | 126 | 30 % | not run |
| 9 | 008_pudding_box | box | 12 | 34 % | 526 | 130 | 40 % | not run |
| 10 | 056_tennis_ball | round | 32 | 42 % | 524 | 201 | 26 % | not run |
| 11 | 040_large_marker | cylinder | 63 | 58 % | 494 | 114 | 45 % | 1/15 |
| 12 | 042_adjustable_wrench | elongated | 3 | 31 % | 427 | 205 | 52 % | not run |
| 13 | 010_potted_meat_can | box | 26 | 35 % | 512 | 79 | 36 % | not run |
| 14 | 015_peach | round | 25 | 34 % | 457 | 104 | 25 % | not run |
| 15 | 030_fork | elongated | 3 | 32 % | 379 | 49 | 48 % | 0/15 |

Shared model after the latest update: 59171 transitions; held-out rotation error 1/5/10/15 steps 0.7 / 3.2 / 6.0 / 8.6° (persistence 3.1 / 7.2° at 5 / 15).

| effector (held-out windows) | rot° @5 | rot° @15 | n |
|---|---|---|---|
| ycb:030_fork/step | 3.2 | 8.6 | 512 |

### Matched-budget arms (same pretrained model snapshot, same 4 000 new ticks)

| position / effector | arm | flips | own orientation bins | own contact bins | own step events | WM rot° @5 (held-out) | MPC SR@30° |
|---|---|---|---|---|---|---|---|
| 02_005_tomato_soup_can | archive_guided | 10 | 41 % | 477 | 77 | 3.6 | 0/15 |
| 02_005_tomato_soup_can | independent | 12 | 31 % | 532 | 172 | 2.4 | 0/15 |
| 02_005_tomato_soup_can | wm_guided | 11 | 35 % | 546 | 124 | 2.7 | 0/15 |
| 02_005_tomato_soup_can | full (sequence) | 8 | 33 % | 464 | 53 | — | 0/15 |
| 06_044_flat_screwdriver | archive_guided | 5 | 44 % | 405 | 116 | 3.1 | 0/15 |
| 06_044_flat_screwdriver | independent | 9 | 51 % | 530 | 439 | 3.5 | 0/15 |
| 06_044_flat_screwdriver | wm_guided | 6 | 50 % | 419 | 162 | 4.8 | 0/15 |
| 06_044_flat_screwdriver | full (sequence) | 4 | 46 % | 405 | 69 | — | 0/15 |
| 10_040_large_marker | archive_guided | 41 | 41 % | 512 | 153 | 4.2 | 0/15 |
| 10_040_large_marker | independent | 57 | 58 % | 579 | 295 | 4.5 | 0/15 |
| 10_040_large_marker | wm_guided | 64 | 58 % | 538 | 213 | 6.8 | 0/15 |
| 10_040_large_marker | full (sequence) | 63 | 58 % | 494 | 114 | — | 1/15 |
| 14_030_fork | archive_guided | 3 | 33 % | 368 | 45 | 3.6 | 0/15 |
| 14_030_fork | independent | 14 | 43 % | 503 | 240 | 4.5 | 0/15 |
| 14_030_fork | wm_guided | 10 | 44 % | 447 | 190 | 3.8 | 0/15 |
| 14_030_fork | full (sequence) | 3 | 32 % | 379 | 49 | — | 0/15 |

### Unseen effectors (zero-shot; test-only play data never used for training)

| effector | group | zero-shot rot° @5 / persistence | @15 / persistence | zero-shot MPC SR@30° |
|---|---|---|---|---|
| 007_tuna_fish_can | novel shape | 3.8 / 5.9 | 10.9 / 15.8 | 1/15 |
| 009_gelatin_box | familiar family | 4.0 / 6.0 | 12.8 / 18.3 | 0/15 |
| 037_scissors | novel shape | 2.4 / 1.6 | 6.4 / 3.7 | 0/15 |
| 043_phillips_screwdriver | familiar family | 3.7 / 3.3 | 12.0 / 9.4 | 0/15 |
| 057_racquetball | familiar family | 3.3 / 6.0 | 11.7 / 18.0 | 1/15 |
