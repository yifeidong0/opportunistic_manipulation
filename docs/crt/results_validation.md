| task | validation rollouts (one per step and contact candidate) that pass | steps with at least one passing contact | runs whose chosen plan was validated: success > 0 | not validated: success > 0 | pooled held-out success, validated vs not | same, only students with both kinds of runs |
|---|---|---|---|---|---|---|
| box_tip | 515/1462 (35 %) | 185/366 (51 %) | 22/24 | 15/36 | 217/288 (263) vs 151/432 (196) | 112/180 (157) vs 86/144 (114) (3 students) |
| box_flip | 395/2304 (17 %) | 186/576 (32 %) | 24/27 | 22/37 | 238/324 (273) vs 140/444 (248) | 135/216 (169) vs 62/276 (149) (5 students) |
| box_turn_air | 290/684 (42 %) | 90/171 (53 %) | 16/16 | 2/12 | 160/192 (171) vs 20/144 (22) | 52/84 (63) vs 20/24 (22) (1 students) |
| tile_slot | 177/468 (38 %) | 75/113 (66 %) | 0/0 | 2/32 | – vs 13/384 (13) | – |
| plate_flip | 2/72 (3 %) | 1/19 (5 %) | 0/0 | 0/6 | – vs 0/72 (0) | – |
| bar_insert | 92/158 (58 %) | 30/42 (71 %) | 6/6 | 0/0 | 66/72 (66) vs – | – |
| ball_stairs | 50/183 (27 %) | 15/57 (26 %) | 0/0 | 1/30 | – vs 1/360 (4) | – |

*A validation rollout runs one step of a candidate sequence with one candidate contact from its resting start; a step passes when any of its contacts passes. Arms of the same student often screen the same sequences, so the pooled counts repeat those checks. Success counts: held-out successes without the force flag (goal reached with any force in brackets). 'Validated' is also a 3× prior when the CEM picks a sequence, so the last two columns are not an independent prediction test.*
