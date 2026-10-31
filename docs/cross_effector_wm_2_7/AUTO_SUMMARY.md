# Auto summary: Phase 2.7 (zero-shot from cube vs cross-object library + model)

| configuration | train objects (8) | unseen objects (4) | all |
|---|---|---|---|
| zero-shot: cube library L40 + cube model W40, hybrid | 89/460 (19 %), flip 34/140 | 42/220 (19 %), flip 1/60 | 131/680 (19 %), flip 35/200 |
| cross-object: L-obj + W-obj, hybrid | 77/460 (17 %), flip 26/140 | 23/220 (10 %), flip 3/60 | 100/680 (15 %), flip 29/200 |
| cross-object: L-obj, library-only | 62/460 (13 %), flip 23/140 | 17/220 (8 %), flip 3/60 | 79/680 (12 %), flip 26/200 |

## Per object (hybrid cross-object / library-only / zero-shot), k/n
| object | family | split | cross-object hybrid | cross-object library | zero-shot |
|---|---|---|---|---|---|
| 065-g_cups | irregular | train | 16/60 | 12/60 | 24/60 |
| 050_medium_clamp | elongated | train | 9/60 | 12/60 | 11/60 |
| 073-c_lego_duplo | box | train | 13/60 | 9/60 | 13/60 |
| 025_mug | irregular | unseen | 10/60 | 8/60 | 26/60 |
| 016_pear | irregular | train | 12/60 | 8/60 | 13/60 |
| 008_pudding_box | box | unseen | 4/60 | 1/60 | 8/60 |
| 005_tomato_soup_can | cylinder | train | 8/60 | 9/60 | 8/60 |
| 040_large_marker | cylinder | unseen | 2/60 | 3/60 | 0/60 |
| 009_gelatin_box | box | train | 6/60 | 5/60 | 7/60 |
| 072-c_toy_airplane | cylinder | train | 7/60 | 6/60 | 10/60 |
| 058_golf_ball | round | train | 6/40 | 1/40 | 3/40 |
| 054_softball | round | unseen | 7/40 | 5/40 | 8/40 |

W-obj held-out rollout error: 2.01° / 9.96° / 25.00° at 1 / 5 / 15 steps; per object (15-step): 005_tomato_soup_can 35.7°, 009_gelatin_box 11.2°, 016_pear 25.6°, 050_medium_clamp 11.2°, 058_golf_ball 32.7°, 065-g_cups 44.7°, 072-c_toy_airplane 26.8°, 073-c_lego_duplo 12.1°
