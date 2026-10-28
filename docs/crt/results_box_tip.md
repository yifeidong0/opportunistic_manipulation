| student | goal only | + teacher roles | + teacher subgoals | + teacher trajectory (soft) | + roles, subgoals, trajectory | plan of the best run | student-fixture contact (best run) | task-fixture contact (best run) | search: runs with a success, median CEM rollouts to it |
|---|---|---|---|---|---|---|---|---|---|
| closed-jaw pushes, 12 mm stop beyond the far side | 8/12 (12) | 10/12 (12) | 8/12 (12) | 9/12 (10) | 7/12 (9) | tip [1.0, 0.0] over stop 100 deg (roles) | 63 % | – | 5/5, median 1 |
| closed-jaw pushes, corner (far + side wall) | no plan | no plan | no plan | 0/12 (0) | 0/12 (0) | follow (all) | 41 % | – | 1/2, median 18 |
| closed-jaw pushes, open table | 0/12 (0) | 0/12 (0) | 0/12 (10) | 0/12 (10) | 0/12 (0) | tip [1.0, 0.0] over edge 90 deg (traj) | 0 % | – | 3/5, median 46 |
| closed-jaw pushes, wall beyond the far side | no plan | no plan | no plan | no plan | no plan | no feasible candidate | – | – | – |
| mounted hook, open table | 12/12 (12) | 12/12 (12) | 12/12 (12) | 11/12 (11) | 5/12 (5) | tip [1.0, 0.0] over edge 90 deg (goal) | 0 % | – | 5/5, median 18 |
| mounted rod, 12 mm stop | 0/12 (7) | 0/12 (7) | 6/12 (12) | 1/12 (11) | 0/12 (2) | tip [1.0, 0.0] over stop 100 deg (subgoals) | 55 % | – | 5/5, median 1 |
| mounted spatula, 12 mm stop | 1/12 (12) | 0/12 (12) | 1/12 (12) | 6/12 (11) | 9/12 (9) | follow (all) | 37 % | – | 5/5, median 1 |
| mounted spatula, open table | 12/12 (12) | 8/12 (8) | 8/12 (8) | 12/12 (12) | 8/12 (11) | tip [1.0, 0.0] over edge 90 deg (goal) | 0 % | – | 5/5, median 3 |

*Cells: held-out successes (goal reached, no explosion or fall, and no sustained contact force above the limit — robot 80 N or fixture 160 N averaged over 4 control steps) / held-out starts, pooled over seeds; in brackets: goal reached with any force. no plan: the search found no sequence with LP-feasible contacts; no valid teacher: the arm was not run because the teacher demonstration does not reach the goal; –: not run. Best run: the highest success among the runs with a plan (arm in brackets). Fixture contact: share of the frames in which the student's own fixtures (stop, wall, rails) or the task's fixtures (platform, stairs, slots, receptacle) carry > 0.3 N. Search: CEM samples (validation rollouts not counted) until the first sample that reaches the goal from a noisier start during the search — not a held-out success; runs without one are counted, not dropped.*

*v1 runs (stopped after the code review): success = goal reached without the force flag recomputed from the rollouts; fixture contact counts all fixtures (task fixtures included), the task-fixture column is empty; the search success ignored the force flag.*
