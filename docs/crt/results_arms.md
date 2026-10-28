| task | information | matched runs | held-out success: pooled k/n = rate [run-level bootstrap 95 %] | minus goal only [paired bootstrap 95 %] | goal reached with any force | runs with any held-out success | role similarity to the teacher | DTW error to the teacher's object path |
|---|---|---|---|---|---|---|---|---|
| box_tip | goal only | 6 | 44/72 = 0.61 [0.28, 0.94] | – | 52/72 = 0.72 [0.39, 0.96] | 4/6 | 0.37 | 3.9 cm / 22° |
| box_tip | + teacher roles | 6 | 42/72 = 0.58 [0.26, 0.90] | -0.03 [-0.12, +0.07] | 51/72 = 0.71 [0.40, 0.94] | 4/6 | 0.39 | 4.2 cm / 20° |
| box_tip | + teacher subgoals | 6 | 44/72 = 0.61 [0.33, 0.83] | +0.00 [-0.21, +0.25] | 60/72 = 0.83 [0.74, 0.93] | 5/6 | 0.43 | 2.9 cm / 19° |
| box_tip | + teacher trajectory (soft) | 6 | 34/72 = 0.47 [0.15, 0.81] | -0.14 [-0.50, +0.11] | 47/72 = 0.65 [0.32, 0.99] | 3/6 | 0.39 | 3.8 cm / 22° |
| box_tip | + roles, subgoals, trajectory | 6 | 49/72 = 0.68 [0.40, 0.85] | +0.07 [-0.18, +0.40] | 59/72 = 0.82 [0.71, 0.92] | 5/6 | 0.42 | 3.3 cm / 18° |
| box_flip | goal only | 1 | 0/12 = 0.00 (1 run) | – | 1/12 = 0.08 (1 run) | 0/1 | 0.61 | 17.2 cm / 115° |
| box_flip | + teacher roles | 1 | 0/12 = 0.00 (1 run) | +0.00 (1 run) | 0/12 = 0.00 (1 run) | 0/1 | 0.64 | 16.8 cm / 110° |
| box_flip | + teacher subgoals | 1 | 0/12 = 0.00 (1 run) | +0.00 (1 run) | 0/12 = 0.00 (1 run) | 0/1 | 0.66 | 10.7 cm / 114° |
| box_flip | + teacher trajectory (soft) | 1 | 0/12 = 0.00 (1 run) | +0.00 (1 run) | 0/12 = 0.00 (1 run) | 0/1 | 0.42 | 3.0 cm / 61° |
| box_flip | + roles, subgoals, trajectory | 1 | 0/12 = 0.00 (1 run) | +0.00 (1 run) | 0/12 = 0.00 (1 run) | 0/1 | 0.61 | 2.8 cm / 36° |

*Matched runs: per task, only the (student, seed) cells in which every arm of the comparison has a plan, so every arm is scored on the same students, seeds and held-out starts. Success: goal reached, no explosion or fall, and no sustained contact force above the limit; goal reached with any force is the secondary column. Intervals are computed over runs, not held-out starts (all starts of a run execute one plan): a two-stage cluster bootstrap (4000 resamples: students with replacement, then each drawn student's runs, i.e. seeds, with replacement), so differences between students and between seeds both count as noise and a gain that comes from one or two students does not separate the arms; minus goal only: the same pooled difference with the matched cells resampled together (paired). An interval that contains 0 does not separate the arms. The traj and all arms also get the teacher's object path as one more candidate sequence.*

*Left out of the matched set: box_tip: 2 of 8 (student, seed) cells left out (push_corner s0: plan in no arm, push_wall s0: plan in no arm); box_flip: 1 of 2 (student, seed) cells left out (push_stop s0: plan in goal/roles/subgoals).*

**Every run: intention-to-treat, runs without a plan, search effort**

| task | information | runs: with a plan / no plan / no valid teacher | intention-to-treat success (no plan = 0 / 12) [run-level bootstrap 95 %] | intention-to-treat goal reached with any force | search: runs with a success, median CEM rollouts to it | validation rollouts (median per run) | teacher path kept as a candidate: runs; success kept vs not |
|---|---|---|---|---|---|---|---|
| box_tip | goal only | 6 / 2 / 0 | 44/72 = 0.61 [0.28, 0.94] | 52/72 = 0.72 [0.39, 0.96] | 4/6, median 14 | 26 | – |
| box_tip | + teacher roles | 6 / 2 / 0 | 42/72 = 0.58 [0.26, 0.90] | 51/72 = 0.71 [0.40, 0.94] | 4/6, median 23 | 26 | – |
| box_tip | + teacher subgoals | 6 / 2 / 0 | 44/72 = 0.61 [0.33, 0.83] | 60/72 = 0.83 [0.74, 0.93] | 5/6, median 21 | 26 | – |
| box_tip | + teacher trajectory (soft) | 6 / 2 / 0 | 34/72 = 0.47 [0.15, 0.81] | 47/72 = 0.65 [0.32, 0.99] | 3/6, median 2 | 24 | 6/8; 34/72 vs – |
| box_tip | + roles, subgoals, trajectory | 6 / 2 / 0 | 49/72 = 0.68 [0.40, 0.85] | 59/72 = 0.82 [0.71, 0.92] | 5/6, median 14 | 26 | 6/8; 49/72 vs – |
| box_flip | goal only | 2 / 0 / 0 | 0/12 = 0.00 (1 run) | 1/12 = 0.08 (1 run) | 1/2, median 26 | 36 | – |
| box_flip | + teacher roles | 2 / 0 / 0 | 0/12 = 0.00 (1 run) | 0/12 = 0.00 (1 run) | 1/2, median 26 | 36 | – |
| box_flip | + teacher subgoals | 2 / 0 / 0 | 0/12 = 0.00 (1 run) | 0/12 = 0.00 (1 run) | 2/2, median 49.5 | 40 | – |
| box_flip | + teacher trajectory (soft) | 1 / 0 / 0 | 0/12 = 0.00 (1 run) | 0/12 = 0.00 (1 run) | 0/1 | 28 | 1/1; 0/12 vs – |
| box_flip | + roles, subgoals, trajectory | 1 / 0 / 0 | 0/12 = 0.00 (1 run) | 0/12 = 0.00 (1 run) | 0/1 | 36 | 1/1; 0/12 vs – |

*Every run. Intention-to-treat: every (student, seed) cell in which every arm of the comparison has a run, for the students that have a plan in at least one arm; a run without a plan counts as 0 successes out of the task's held-out starts (seeds run by one arm only are left out). Search: runs (of those with a plan) whose CEM found a sample that reaches the goal from a noisier start, and the median number of CEM samples to the first one among them; transition-validation rollouts are listed separately. Teacher path kept: in how many traj / all runs the teacher's object path ('follow') survived screening and was among the candidate sequences; held-out success of the runs with it vs without it. Where it was not kept, the arm differs from goal only by its soft cost terms and ranking.*
