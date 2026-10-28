**k_seq 4: all candidates refined (the v2 protocol)** — held-out success without a force flag / 12 (– = not run yet; no plan = 0/12).

| task | student | goal only | + roles | + subgoals | + trajectory | all v2 | + constraints (C) | + wrench (C) | + transitions (C) | + physics (C) |
|---|---|---|---|---|---|---|---|---|---|---|
| box_tip | push_stop | 12 | 12 | 12 | 12 | 9 | 12 | 12 | 12 | 12 |
| box_tip | spatula_table | 12 | 11 | 8 | 11 | 11 | 4 | 11 | 12 | 9 |
| box_tip | hook_table | 12 | 9 | 9 | 0 | 9 | 12 | 7 | 7 | 0 |
| box_tip | rod_stop | 0 | 0 | 7 | 0 | 10 | 0 | 0 | 0 | 5 |
| box_tip | spatula_stop | 8 | 10 | 8 | 11 | 10 | 9 | 12 | 10 | 9 |
| box_flip | push_stop | 5 | 3 | 4 | 4 | 5 | 6 | 5 | 3 | 5 |
| box_flip | push_stops | 12 | 8 | 12 | 12 | 12 | 11 | 12 | 12 | 12 |
| box_flip | spatula_stop | 10 | 7 | 4 | 7 | 12 | 9 | 11 | 9 | 9 |
| box_flip | hook_table | 10 | 10 | 9 | 8 | 0 | 0 | 10 | 10 | 0 |
| box_flip | rod_stop | 5 | 8 | 0 | 10 | 8 | 10 | 1 | 1 | 9 |
| box_flip | spatula_table | 12 | 9 | 0 | 7 | 0 | 0 | 9 | 11 | 0 |
| box_turn_air | push_stop | 12 | 12 | 12 | 12 | 12 | 12 | 12 | 12 | 12 |
| box_turn_air | spatula_stop | 6 | 3 | 8 | 10 | 10 | 10 | 9 | 6 | 10 |
| **total** | | 116/156 | 102/156 | 93/156 | 104/156 | 108/156 | 95/156 | 111/156 | 105/156 | 92/156 |
| **minus goal only, same cells** | | – | -14 of 156 | -23 of 156 | -12 of 156 | -8 of 156 | -21 of 156 | -5 of 156 | -11 of 156 | -24 of 156 |

**k_seq 1: only the top-ranked sequence is refined (the ranking decides)** — held-out success without a force flag / 12 (– = not run yet; no plan = 0/12).

| task | student | goal only | + roles | + subgoals | + trajectory | all v2 | + constraints (C) | + wrench (C) | + transitions (C) | + physics (C) |
|---|---|---|---|---|---|---|---|---|---|---|
| box_tip | push_stop | 12 | 12 | 12 | 0 | 0 | 12 | 12 | 12 | 12 |
| box_tip | spatula_table | 12 | 9 | 12 | 12 | 12 | 8 | 12 | 12 | 12 |
| box_tip | hook_table | 10 | 12 | 10 | 12 | 10 | 12 | 6 | 5 | 7 |
| box_tip | rod_stop | 3 | 9 | 3 | 2 | 9 | 3 | 3 | 11 | 9 |
| box_tip | spatula_stop | 9 | 9 | 9 | 12 | 12 | 8 | 12 | 9 | 1 |
| box_flip | push_stop | 7 | 6 | 7 | 0 | 0 | 4 | 6 | 6 | 5 |
| box_flip | push_stops | 0 | 0 | 12 | 0 | 0 | 11 | 0 | 0 | 12 |
| box_flip | spatula_stop | 12 | 12 | 12 | 12 | 8 | 12 | 12 | 12 | 12 |
| box_flip | hook_table | 0 | 3 | 7 | 0 | 0 | 1 | 0 | 0 | 9 |
| box_flip | rod_stop | 10 | 12 | 10 | 9 | 9 | 7 | 6 | 6 | 7 |
| box_flip | spatula_table | 0 | 0 | 7 | 0 | 0 | 7 | 0 | 0 | 7 |
| box_turn_air | push_stop | 12 | 12 | 12 | 12 | 12 | 12 | 12 | 12 | 12 |
| box_turn_air | spatula_stop | 9 | 9 | 9 | 12 | 9 | 9 | 12 | 12 | 12 |
| **total** | | 96/156 | 105/156 | 122/156 | 83/156 | 81/156 | 106/156 | 93/156 | 97/156 | 117/156 |
| **minus goal only, same cells** | | – | +9 of 156 | +26 of 156 | -13 of 156 | -15 of 156 | +10 of 156 | -3 of 156 | +1 of 156 | +21 of 156 |

*One run per cell and arm (seed 0); differences of a few starts are within run-to-run variance (the same cell scores 0/12 and 12/12 in different arms).*
