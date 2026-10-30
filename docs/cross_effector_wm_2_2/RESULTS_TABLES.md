# Phase 2.2 result tables (generated; all cells measured, 15 trials per cell unless stated)

## eval

| selector @actions | 004_sugar_box | 013_apple | 030_fork | 040_large_marker | total | by goal | safety stops |
|---|---|---|---|---|---|---|---|
| hyb_bigft_a200 | 1/15 | 8/15 | 0/15 | 4/15 | 13/60 (22 %) | yaw90 6/20, yaw180 3/20, flip90 4/20 | 9 |
| lib2_a200 | 1/15 | 9/15 | 0/15 | 5/15 | 15/60 (25 %) | yaw90 8/20, yaw180 5/20, flip90 2/20 | 6 |
| lib_a120 | 0/15 | 2/15 | 0/15 | 2/15 | 4/60 (7 %) | yaw90 2/20, yaw180 1/20, flip90 1/20 | 7 |
| lib_a200 | 2/15 | 6/15 | 2/15 | 5/15 | 15/60 (25 %) | yaw90 10/20, yaw180 2/20, flip90 3/20 | 9 |
| model_bigft_a200 | 1/15 | 8/15 | not run | 3/15 | 12/45 (27 %) | yaw90 6/15, yaw180 3/15, flip90 3/15 | 3 |
| oracle2_a200 | not run | 10/15 | not run | not run | 10/15 (67 %) | yaw90 5/5, yaw180 3/5, flip90 2/5 | 2 |
| oracle_a120 | 2/15 | 6/15 | 1/15 | 1/15 | 10/60 (17 %) | yaw90 6/20, yaw180 1/20, flip90 3/20 | 3 |
| oracle_a200 | 4/15 | 13/15 | 6/15 | 10/15 | 33/60 (55 %) | yaw90 16/20, yaw180 9/20, flip90 8/20 | 11 |
| random_a200 | 0/15 | 2/15 | 0/15 | 3/15 | 5/60 (8 %) | yaw90 3/20, yaw180 0/20, flip90 2/20 | 11 |

## eval_ood

| selector @actions | 009_gelatin_box | 043_phillips_screwdriver | 057_racquetball | total | by goal | safety stops |
|---|---|---|---|---|---|---|
| hyb_bigft_a200 | 4/15 | not run | 10/15 | 14/30 (47 %) | yaw90 8/10, yaw180 4/10, flip90 2/10 | 2 |
| hyb_bigft_few_a200 | 5/15 | not run | not run | 5/15 (33 %) | yaw90 4/5, yaw180 0/5, flip90 1/5 | 2 |
| lib_a200 | 3/15 | 0/15 | 7/15 | 10/45 (22 %) | yaw90 4/15, yaw180 2/15, flip90 4/15 | 3 |
| lib_few_a200 | 4/15 | not run | 7/15 | 11/30 (37 %) | yaw90 7/10, yaw180 2/10, flip90 2/10 | 1 |

## Play passes

| pass | effector | ticks | primitives | effect bins | rot ≥ 45° | flips | fixture | completed | wall s |
|---|---|---|---|---|---|---|---|---|---|
| few | 007_tuna_fish_can | 3000 | 4035 | 114 | 496 | 177 | 436 | 40 % | 121 |
| few | 009_gelatin_box | 3001 | 4037 | 114 | 501 | 179 | 446 | 40 % | 181 |
| few | 037_scissors | 3001 | 4028 | 114 | 497 | 177 | 443 | 40 % | 200 |
| few | 043_phillips_screwdriver | 3001 | 4036 | 114 | 495 | 178 | 437 | 40 % | 290 |
| few | 057_racquetball | 3001 | 4023 | 114 | 502 | 180 | 443 | 40 % | 96 |
| g1 | 004_sugar_box | 16000 | 244 | 53 | 19 | 12 | 11 | 23 % | 199 |
| g1 | 005_tomato_soup_can | 16000 | 256 | 65 | 32 | 14 | 27 | 39 % | 205 |
| g1 | 008_pudding_box | 16001 | 254 | 66 | 25 | 7 | 36 | 33 % | 213 |
| g1 | 010_potted_meat_can | 16000 | 255 | 65 | 28 | 8 | 32 | 35 % | 206 |
| g1 | 013_apple | 16001 | 271 | 65 | 63 | 23 | 42 | 45 % | 180 |
| g1 | 015_peach | 16000 | 275 | 70 | 53 | 8 | 45 | 53 % | 182 |
| g1 | 017_orange | 16001 | 281 | 62 | 44 | 20 | 20 | 59 % | 240 |
| g1 | 030_fork | 16001 | 254 | 48 | 22 | 6 | 16 | 35 % | 188 |
| g1 | 031_spoon | 16000 | 250 | 46 | 23 | 11 | 13 | 33 % | 177 |
| g1 | 040_large_marker | 16000 | 263 | 66 | 28 | 11 | 35 | 46 % | 194 |
| g1 | 042_adjustable_wrench | 16001 | 247 | 48 | 12 | 6 | 11 | 28 % | 199 |
| g1 | 044_flat_screwdriver | 16001 | 239 | 47 | 14 | 2 | 31 | 28 % | 271 |
| g1 | 056_tennis_ball | 16001 | 262 | 73 | 43 | 16 | 46 | 47 % | 195 |
| g1 | 061_foam_brick | 16000 | 268 | 66 | 32 | 10 | 38 | 49 % | 252 |
| g1 | 065-a_cups | 16000 | 286 | 70 | 55 | 22 | 31 | 52 % | 206 |
| g2 | 004_sugar_box | 16001 | 4571 | 116 | 509 | 183 | 447 | 36 % | 1539 |
| g2 | 005_tomato_soup_can | 16001 | 4576 | 117 | 544 | 193 | 494 | 37 % | 1406 |
| g2 | 013_apple | 16000 | 4622 | 116 | 533 | 195 | 467 | 37 % | 1002 |
| g2 | 031_spoon | 16000 | 4568 | 114 | 509 | 183 | 454 | 36 % | 1257 |
| g2 | 061_foam_brick | 16000 | 4596 | 115 | 525 | 186 | 467 | 37 % | 1292 |
| indep32 | 013_apple | 8001 | 140 | 48 | 21 | 9 | 13 | 47 % | 250 |
| indep32 | 030_fork | 8000 | 126 | 33 | 7 | 1 | 5 | 35 % | 236 |
| randexp32 | 013_apple | 8001 | 143 | 50 | 23 | 7 | 17 | 57 % | 267 |
| randexp32 | 030_fork | 8001 | 121 | 32 | 16 | 1 | 9 | 36 % | 261 |
| seeded | 013_apple | 8001 | 3760 | 115 | 460 | 166 | 421 | 41 % | 245 |
| seeded | 030_fork | 8000 | 3772 | 114 | 476 | 171 | 424 | 41 % | 238 |

## Models

- **big**: partial; train transitions —; held-out rotation error 1/5/15 steps: 
- **bigft**: done; train transitions 396634; held-out rotation error 1/5/15 steps: 0.35°, 1.64°, 5.60°; wall 25 min
- **g1wide**: partial; train transitions —; held-out rotation error 1/5/15 steps: 
