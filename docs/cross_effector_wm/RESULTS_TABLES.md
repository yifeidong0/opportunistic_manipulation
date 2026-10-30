Generated from the Phase 2 metrics (commit a85d3ab, status running).

### Knowledge-guided sequence (fixed step, 4 000 ticks per effector)

| # | effector | family | flips | own orientation bins | own contact bins | own step events | contact ticks | MPC SR@30° (play-proposal) |
|---|---|---|---|---|---|---|---|---|
| 1 | 004_sugar_box | box | 16 | 31 % | 592 | 242 | 59 % | not run |
| 2 | 013_apple | round | 39 | 47 % | 570 | 230 | 31 % | not run |
| 3 | 005_tomato_soup_can | cylinder | 8 | 33 % | 464 | 53 | 39 % | 0/15 |
| 4 | 031_spoon | elongated | 2 | 41 % | 439 | 135 | 49 % | not run |
| 5 | 061_foam_brick | box | 15 | 47 % | 537 | 179 | 38 % | not run |
| 6 | 017_orange | round | 36 | 49 % | 480 | 99 | 29 % | not run |
| 7 | 044_flat_screwdriver | elongated | 4 | 46 % | 405 | 69 | 48 % | not run |
| 8 | 065-a_cups | irregular | not run | | | | | |
| 9 | 008_pudding_box | box | not run | | | | | |
| 10 | 056_tennis_ball | round | not run | | | | | |
| 11 | 040_large_marker | cylinder | not run | | | | | |
| 12 | 042_adjustable_wrench | elongated | not run | | | | | |
| 13 | 010_potted_meat_can | box | not run | | | | | |
| 14 | 015_peach | round | not run | | | | | |
| 15 | 030_fork | elongated | not run | | | | | |

Shared model after the latest update: 23402 transitions; held-out rotation error 1/5/10/15 steps 0.8 / 4.0 / 9.6 / 16.1° (persistence 6.2 / 19.4° at 5 / 15).

| effector (held-out windows) | rot° @5 | rot° @15 | n |
|---|---|---|---|
| ycb:017_orange/step | 4.0 | 16.1 | 512 |

### Matched-budget arms (same pretrained model snapshot, same 4 000 new ticks)

| position / effector | arm | flips | own orientation bins | own contact bins | own step events | WM rot° @5 (held-out) | MPC SR@30° |
|---|---|---|---|---|---|---|---|
| 02_005_tomato_soup_can | archive_guided | 10 | 41 % | 477 | 77 | 3.6 | 0/15 |
| 02_005_tomato_soup_can | independent | 12 | 31 % | 532 | 172 | 2.4 | 0/15 |
| 02_005_tomato_soup_can | wm_guided | 11 | 35 % | 546 | 124 | 2.7 | 0/15 |
| 02_005_tomato_soup_can | full (sequence) | 8 | 33 % | 464 | 53 | — | 0/15 |
| 06_044_flat_screwdriver | independent | 9 | 51 % | 530 | 439 | not run | not run |
| 06_044_flat_screwdriver | wm_guided | 6 | 50 % | 419 | 162 | not run | not run |
| 06_044_flat_screwdriver | full (sequence) | 4 | 46 % | 405 | 69 | — | not run |

### Unseen effectors (zero-shot; test-only play data never used for training)

| effector | group | zero-shot rot° @5 / persistence | @15 / persistence | zero-shot MPC SR@30° |
|---|---|---|---|---|
