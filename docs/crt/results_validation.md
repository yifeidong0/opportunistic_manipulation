| task | validation rollouts (one per step and contact candidate) that pass | steps with at least one passing contact | runs whose chosen plan was validated: success > 0 | not validated: success > 0 | pooled held-out success, validated vs not | same, only students with both kinds of runs |
|---|---|---|---|---|---|---|
| box_tip | 344/1006 (34 %) | 117/252 (46 %) | 13/14 | 10/28 | 135/168 (160) vs 102/336 (133) | 54/84 (78) vs 63/96 (77) (3 students) |
| box_flip | 234/1408 (17 %) | 104/352 (30 %) | 12/14 | 14/26 | 121/168 (135) vs 92/312 (158) | 65/108 (78) vs 0/72 (0) (3 students) |
| box_turn_air | 204/524 (39 %) | 64/131 (49 %) | 10/10 | 0/10 | 97/120 (105) vs 0/120 (0) | – |
| tile_slot | 159/420 (38 %) | 69/105 (66 %) | 0/0 | 0/30 | – vs 0/360 (0) | – |
| plate_flip | 0/56 (0 %) | 0/14 (0 %) | 0/0 | 0/5 | – vs 0/60 (0) | – |
| bar_insert | 83/140 (59 %) | 25/35 (71 %) | 5/5 | 0/0 | 55/60 (55) vs – | – |
| ball_stairs | 50/183 (27 %) | 15/57 (26 %) | 0/0 | 1/30 | – vs 1/360 (4) | – |

*A validation rollout runs one step of a candidate sequence with one candidate contact from its resting start; a step passes when any of its contacts passes. Arms of the same student often screen the same sequences, so the pooled counts repeat those checks. Success counts: held-out successes without the force flag (goal reached with any force in brackets). 'Validated' is also a 3× prior when the CEM picks a sequence, so the last two columns are not an independent prediction test.*
