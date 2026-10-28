**Hypothesis A — is the search already easy?** For each (task, student) cell: the number of sequences the search finds that reach the goal, how many survive the contact allocation (kept, ≤ 4), and the rank in each arm's kept list of the first sequence that works (held-out success ≥ 1/2 in some arm's run). Rank 0 = the arm's first choice; – = no working sequence in its list.

| task | student | goal sequences found | working sequences | rank of first working: goal only | rank of first working: + roles | rank of first working: + subgoals | rank of first working: + trajectory | rank of first working: all |
|---|---|---|---|---|---|---|---|---|
| ball_stairs | hook_table | 1 | 0 | – | – | – | – | – |
| ball_stairs | jaw_table | 1 | 0 | – | – | – | – | – |
| ball_stairs | push_rails | 3 | 0 | – | – | – | – | – |
| ball_stairs | push_table | 1 | 0 | – | – | – | – | – |
| ball_stairs | rod_rails | 3 | 0 | – | – | – | – | – |
| ball_stairs | spatula_table | 1 | 0 | – | – | – | – | – |
| bar_insert | jaw_table | 72 | 2 | 0 | 0 | 0 | 0 | 0 |
| box_flip | hook_table | 15 | 2 | 2 | 2 | 3 | 3 | – |
| box_flip | push_corner | 9 | 0 | – | – | – | – | – |
| box_flip | push_stop | 5 | 0 | – | – | – | – | – |
| box_flip | push_stops | 5 | 1 | 2 | 2 | 0 | 3 | 1 |
| box_flip | push_table | 15 | 0 | – | – | – | – | – |
| box_flip | rod_stop | 5 | 1 | 0 | 0 | 0 | 1 | 1 |
| box_flip | spatula_stop | 5 | 1 | 0 | 0 | 0 | 1 | 1 |
| box_flip | spatula_table | 15 | 1 | 2 | 2 | – | 3 | – |
| box_tip | hook_table | 4 | 1 | 0 | 0 | 0 | 1 | 1 |
| box_tip | push_corner | 5 | 0 | – | – | – | – | – |
| box_tip | push_stop | 3 | 1 | 0 | 0 | 0 | 1 | 1 |
| box_tip | push_table | 4 | 0 | – | – | – | – | – |
| box_tip | push_wall | 1 | 0 | – | – | – | – | – |
| box_tip | rod_stop | 3 | 1 | 0 | 0 | 0 | 1 | 1 |
| box_tip | spatula_stop | 3 | 2 | 0 | 0 | 0 | 0 | 0 |
| box_tip | spatula_table | 4 | 2 | 0 | 0 | 0 | 0 | 0 |
| box_turn_air | push_corner | 6 | 0 | – | – | – | – | – |
| box_turn_air | push_stop | 3 | 1 | 0 | 0 | 0 | 0 | 0 |
| box_turn_air | push_table | 6 | 0 | – | – | – | – | – |
| box_turn_air | spatula_stop | 3 | 1 | 0 | 0 | 0 | 0 | 0 |
| plate_flip | jaw_table | 36 | 0 | – | – | – | – | – |
| plate_flip | push_table | 18 | 0 | – | – | – | – | – |
| tile_slot | hook_table | 1 | 0 | – | – | – | – | – |
| tile_slot | push_stop | 1 | 0 | – | – | – | – | – |
| tile_slot | rod_stop | 1 | 0 | – | – | – | – | – |
| tile_slot | spatula_stop | 1 | 0 | – | – | – | – | – |

*Of 13 cells with a working sequence, goal only ranks one first in 10; the teacher arms rank one first in: + roles 10, + subgoals 11, + trajectory 5, all 5.*

**Hypothesis B — does the teacher's prior move the student away from what works?** Cells where an arm's first candidate differs from goal only's first candidate; held-out success of the two runs (success without a force flag / 12).

| task | student | arm | goal only: first candidate → held-out | this arm: first candidate → held-out |
|---|---|---|---|---|
| ball_stairs | hook_table | + trajectory | climb → 0/12 | follow → 0/12 |
| ball_stairs | hook_table | all | climb → 0/12 | follow → 0/12 |
| ball_stairs | rod_rails | + subgoals | climb → 0/12 | slide to_rail_l 2 cm -> climb → 0/12 |
| box_flip | hook_table | + subgoals | tip [-0.0, -1.0] over edge 90 deg -> tip [-0.0, -1.0] over edge 90 deg → 10/12 | tip [1.0, 0.0] over edge 90 deg -> tip [1.0, -0.0] over edge 90 deg → 9/12 |
| box_flip | hook_table | + trajectory | tip [-0.0, -1.0] over edge 90 deg -> tip [-0.0, -1.0] over edge 90 deg → 10/12 | follow → 8/12 |
| box_flip | hook_table | all | tip [-0.0, -1.0] over edge 90 deg -> tip [-0.0, -1.0] over edge 90 deg → 10/12 | follow → 0/12 |
| box_flip | push_corner | + subgoals | tip [-0.0, -1.0] over edge 90 deg -> tip [-0.0, -1.0] over edge 90 deg → 0/12 | tip [1.0, 0.0] over edge, down wall 90 deg -> tip [-0.0, 1.0] over edge, down wall_side 90 deg -> tip [1.0, 0.0] over edge, down wall 90 deg → 0/12 |
| box_flip | push_corner | all | tip [-0.0, -1.0] over edge 90 deg -> tip [-0.0, -1.0] over edge 90 deg → 0/12 | tip [-0.0, -1.0] over edge 90 deg -> slide to_wall_side 9 cm -> tip [-0.0, -1.0] over edge 90 deg → 0/12 |
| box_flip | push_stop | + trajectory | tip [1.0, 0.0] over stop 100 deg -> tip [1.0, 0.0] over edge 80 deg → 5/12 | follow → 4/12 |
| box_flip | push_stop | all | tip [1.0, 0.0] over stop 100 deg -> tip [1.0, 0.0] over edge 80 deg → 5/12 | follow → 5/12 |
| box_flip | push_stops | + subgoals | tip [-0.0, -1.0] over edge 90 deg -> tip [-0.0, -1.0] over edge 90 deg → 12/12 | tip [1.0, 0.0] over stop 100 deg -> tip [1.0, 0.0] over edge 87 deg (53+34) → 12/12 |
| box_flip | push_stops | + trajectory | tip [-0.0, -1.0] over edge 90 deg -> tip [-0.0, -1.0] over edge 90 deg → 12/12 | follow → 12/12 |
| box_flip | push_stops | all | tip [-0.0, -1.0] over edge 90 deg -> tip [-0.0, -1.0] over edge 90 deg → 12/12 | follow → 12/12 |
| box_flip | push_table | + subgoals | tip [-0.0, -1.0] over edge 90 deg -> tip [-0.0, -1.0] over edge 90 deg → 0/12 | tip [1.0, 0.0] over edge 90 deg -> tip [1.0, -0.0] over edge 90 deg → 0/12 |
| box_flip | push_table | + trajectory | tip [-0.0, -1.0] over edge 90 deg -> tip [-0.0, -1.0] over edge 90 deg → 0/12 | follow → 0/12 |
| box_flip | push_table | all | tip [-0.0, -1.0] over edge 90 deg -> tip [-0.0, -1.0] over edge 90 deg → 0/12 | follow → 0/12 |
| box_flip | rod_stop | + trajectory | tip [1.0, 0.0] over stop 100 deg -> tip [1.0, 0.0] over edge 80 deg → 5/12 | follow → 10/12 |
| box_flip | rod_stop | all | tip [1.0, 0.0] over stop 100 deg -> tip [1.0, 0.0] over edge 80 deg → 5/12 | follow → 8/12 |
| box_flip | spatula_stop | + trajectory | tip [1.0, 0.0] over stop 100 deg -> tip [1.0, 0.0] over edge 80 deg → 10/12 | follow → 7/12 |
| box_flip | spatula_stop | all | tip [1.0, 0.0] over stop 100 deg -> tip [1.0, 0.0] over edge 80 deg → 10/12 | follow → 12/12 |
| box_flip | spatula_table | + subgoals | tip [-0.0, -1.0] over edge 90 deg -> tip [-0.0, -1.0] over edge 90 deg → 12/12 | tip [1.0, 0.0] over edge 90 deg -> tip [1.0, -0.0] over edge 90 deg → 0/12 |
| box_flip | spatula_table | + trajectory | tip [-0.0, -1.0] over edge 90 deg -> tip [-0.0, -1.0] over edge 90 deg → 12/12 | follow → 7/12 |
| box_flip | spatula_table | all | tip [-0.0, -1.0] over edge 90 deg -> tip [-0.0, -1.0] over edge 90 deg → 12/12 | follow → 0/12 |
| box_tip | hook_table | + trajectory | tip [1.0, 0.0] over edge 90 deg → 12/12 | follow → 0/12 |
| box_tip | hook_table | all | tip [1.0, 0.0] over edge 90 deg → 12/12 | follow → 9/12 |
| box_tip | push_stop | + trajectory | tip [1.0, 0.0] over stop 100 deg → 12/12 | follow → 12/12 |
| box_tip | push_stop | all | tip [1.0, 0.0] over stop 100 deg → 12/12 | follow → 9/12 |
| box_tip | push_table | + trajectory | tip [1.0, 0.0] over edge 90 deg → 0/12 | follow → 0/12 |
| box_tip | push_table | all | tip [1.0, 0.0] over edge 90 deg → 0/12 | follow → 0/12 |
| box_tip | rod_stop | + trajectory | tip [1.0, 0.0] over stop 100 deg → 0/12 | follow → 0/12 |
| box_tip | rod_stop | all | tip [1.0, 0.0] over stop 100 deg → 0/12 | follow → 10/12 |
| box_tip | spatula_stop | + trajectory | tip [1.0, 0.0] over stop 100 deg → 8/12 | follow → 11/12 |
| box_tip | spatula_stop | all | tip [1.0, 0.0] over stop 100 deg → 8/12 | follow → 10/12 |
| box_tip | spatula_table | + trajectory | tip [1.0, 0.0] over edge 90 deg → 12/12 | follow → 11/12 |
| box_tip | spatula_table | all | tip [1.0, 0.0] over edge 90 deg → 12/12 | follow → 11/12 |

*Teacher-reordered first choices: 6 better than goal only, 13 worse, 16 equal.*
