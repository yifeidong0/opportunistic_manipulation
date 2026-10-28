| task | information | matched runs | held-out success: pooled k/n = rate [run-level bootstrap 95 %] | minus goal only [paired bootstrap 95 %] | goal reached with any force | runs with any held-out success | role similarity to the teacher | DTW error to the teacher's object path |
|---|---|---|---|---|---|---|---|---|
| box_tip | goal only | 6 | 33/72 = 0.46 [0.12, 0.83] | – | 55/72 = 0.76 [0.43, 1.00] | 4/6 | 0.37 | 3.6 cm / 21° |
| box_tip | + teacher roles | 6 | 30/72 = 0.42 [0.11, 0.75] | -0.04 [-0.17, +0.07] | 51/72 = 0.71 [0.39, 0.94] | 3/6 | 0.35 | 3.9 cm / 19° |
| box_tip | + teacher subgoals | 6 | 35/72 = 0.49 [0.21, 0.75] | +0.03 [-0.17, +0.25] | 66/72 = 0.92 [0.81, 1.00] | 5/6 | 0.36 | 2.8 cm / 17° |
| box_tip | + teacher trajectory (soft) | 6 | 39/72 = 0.54 [0.22, 0.85] | +0.08 [-0.03, +0.22] | 65/72 = 0.90 [0.86, 0.94] | 5/6 | 0.31 | 2.7 cm / 17° |
| box_tip | + roles, subgoals, trajectory | 6 | 29/72 = 0.40 [0.17, 0.64] | -0.06 [-0.35, +0.28] | 36/72 = 0.50 [0.22, 0.75] | 4/6 | 0.34 | 4.1 cm / 22° |
| box_flip | goal only | 3 | 0/36 = 0.00 [0.00, 0.00] | – | 2/36 = 0.06 [0.00, 0.17] | 0/3 | 0.41 | 15.8 cm / 98° |
| box_flip | + teacher roles | 3 | 0/36 = 0.00 [0.00, 0.00] | +0.00 [+0.00, +0.00] | 2/36 = 0.06 [0.00, 0.17] | 0/3 | 0.44 | 15.5 cm / 105° |
| box_flip | + teacher subgoals | 3 | 0/36 = 0.00 [0.00, 0.00] | +0.00 [+0.00, +0.00] | 0/36 = 0.00 [0.00, 0.00] | 0/3 | 0.59 | 12.4 cm / 84° |
| box_flip | + teacher trajectory (soft) | 3 | 0/36 = 0.00 [0.00, 0.00] | +0.00 [+0.00, +0.00] | 19/36 = 0.53 [0.00, 0.83] | 0/3 | 0.20 | 6.7 cm / 48° |
| box_flip | + roles, subgoals, trajectory | 3 | 0/36 = 0.00 [0.00, 0.00] | +0.00 [+0.00, +0.00] | 18/36 = 0.50 [0.00, 1.00] | 0/3 | 0.26 | 4.5 cm / 20° |

*Matched runs: per task, only the (student, seed) cells in which every arm of the comparison has a plan, so every arm is scored on the same students, seeds and held-out starts. Success: goal reached, no explosion or fall, and no sustained contact force above the limit; goal reached with any force is the secondary column. Intervals are computed over runs, not held-out starts (all starts of a run execute one plan): a two-stage cluster bootstrap (4000 resamples: students with replacement, then each drawn student's runs, i.e. seeds, with replacement), so differences between students and between seeds both count as noise and a gain that comes from one or two students does not separate the arms; minus goal only: the same pooled difference with the matched cells resampled together (paired). An interval that contains 0 does not separate the arms. The traj and all arms also get the teacher's object path as one more candidate sequence.*

*Left out of the matched set: box_tip: 2 of 8 (student, seed) cells left out (push_corner s0: plan in traj/all, push_wall s0: plan in no arm).*

*Runs in the v1 format (stopped after the code review) are included where present; the status line in section 1 gives the counts.*

**Every run: intention-to-treat, runs without a plan, search effort**

| task | information | runs: with a plan / no plan / no valid teacher | intention-to-treat success (no plan = 0 / 12) [run-level bootstrap 95 %] | intention-to-treat goal reached with any force | search: runs with a success, median CEM rollouts to it | validation rollouts (median per run) | teacher path kept as a candidate: runs; success kept vs not |
|---|---|---|---|---|---|---|---|
| box_tip | goal only | 6 / 2 / 0 | 33/84 = 0.39 [0.11, 0.73] | 55/84 = 0.65 [0.31, 0.94] | 5/6, median 1 | 26 | – |
| box_tip | + teacher roles | 6 / 2 / 0 | 30/84 = 0.36 [0.10, 0.67] | 51/84 = 0.61 [0.29, 0.89] | 5/6, median 1 | 26 | – |
| box_tip | + teacher subgoals | 6 / 2 / 0 | 35/84 = 0.42 [0.17, 0.69] | 66/84 = 0.79 [0.50, 0.98] | 6/6, median 1 | 26 | – |
| box_tip | + teacher trajectory (soft) | 7 / 1 / 0 | 39/84 = 0.46 [0.17, 0.76] | 65/84 = 0.77 [0.50, 0.93] | 6/7, median 3.5 | 24 | 7/8; 39/84 vs – (v1: from the candidate list) |
| box_tip | + roles, subgoals, trajectory | 7 / 1 / 0 | 29/84 = 0.35 [0.11, 0.57] | 36/84 = 0.43 [0.18, 0.69] | 7/7, median 8 | 24 | 7/8; 29/84 vs – (v1: from the candidate list) |
| box_flip | goal only | 3 / 0 / 0 | 0/36 = 0.00 [0.00, 0.00] | 2/36 = 0.06 [0.00, 0.17] | 1/3, median 37 | 40 | – |
| box_flip | + teacher roles | 3 / 0 / 0 | 0/36 = 0.00 [0.00, 0.00] | 2/36 = 0.06 [0.00, 0.17] | 1/3, median 37 | 40 | – |
| box_flip | + teacher subgoals | 3 / 0 / 0 | 0/36 = 0.00 [0.00, 0.00] | 0/36 = 0.00 [0.00, 0.00] | 0/3 | 40 | – |
| box_flip | + teacher trajectory (soft) | 3 / 0 / 0 | 0/36 = 0.00 [0.00, 0.00] | 19/36 = 0.53 [0.00, 0.83] | 2/3, median 17 | 32 | 2/3; 0/24 vs 0/12 (v1: from the candidate list) |
| box_flip | + roles, subgoals, trajectory | 3 / 0 / 0 | 0/36 = 0.00 [0.00, 0.00] | 18/36 = 0.50 [0.00, 1.00] | 2/3, median 12 | 32 | 2/3; 0/24 vs 0/12 (v1: from the candidate list) |

*Every run. Intention-to-treat: every (student, seed) cell in which every arm of the comparison has a run, for the students that have a plan in at least one arm; a run without a plan counts as 0 successes out of the task's held-out starts (seeds run by one arm only are left out). Search: runs (of those with a plan) whose CEM found a sample that reaches the goal from a noisier start, and the median number of CEM samples to the first one among them; transition-validation rollouts are listed separately. Teacher path kept: in how many traj / all runs the teacher's object path ('follow') survived screening and was among the candidate sequences; held-out success of the runs with it vs without it. Where it was not kept, the arm differs from goal only by its soft cost terms and ranking.*
