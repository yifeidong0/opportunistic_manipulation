![](results/crt/fig/roles_box_tip.png)

*Which surface holds which role, as a share of the time with a hand / robot contact (computed from the simulation in the same way for teacher and students; the student columns are the clips below).*

@video[results/crt/teachers/box_tip/teacher.mp4](Teacher: simulated MANO hand, physics, reaches the goal; robust on 88 % of 8 noisy starts. Arrows: measured contact normal forces on the object, per finger; green = table / fixture. Roles at the top: the contact state M_t computed from the simulation.)

@video[results/crt/media/box_tip__hook_table__goal_s0.mp4](Teacher (left, aligned by object-motion progress) and student (right): mounted hook, open table, goal only; plan tip [1.0, 0.0] over edge 90 deg; held-out goal success 12/12 (12 without a sustained force flag).)

@video[results/crt/media/box_tip__push_stop__goal_s0.mp4](Teacher (left, aligned by object-motion progress) and student (right): closed-jaw pushes, 12 mm stop beyond the far side, goal only; plan tip [1.0, 0.0] over stop 100 deg; held-out goal success 12/12 (8 without a sustained force flag), fixture carries force on 65 % of the frames.)

@video[results/crt/media/box_tip__rod_stop__subgoals_s0.mp4](Teacher (left, aligned by object-motion progress) and student (right): mounted rod, 12 mm stop, + teacher subgoals; plan tip [1.0, 0.0] over stop 100 deg; held-out goal success 12/12 (6 without a sustained force flag), fixture carries force on 55 % of the frames; **this rollout pushes with a sustained force above the 80 N limit**.)

@video[results/crt/media/box_tip__spatula_stop__goal_s0.mp4](Teacher (left, aligned by object-motion progress) and student (right): mounted spatula, 12 mm stop, goal only; plan tip [1.0, 0.0] over stop 100 deg; held-out goal success 12/12 (1 without a sustained force flag), fixture carries force on 65 % of the frames; **this rollout pushes with a sustained force above the 80 N limit**.)

@video[results/crt/media/box_tip__spatula_table__traj_s0.mp4](Teacher (left, aligned by object-motion progress) and student (right): mounted spatula, open table, + teacher trajectory (soft); plan follow; held-out goal success 12/12 (12 without a sustained force flag).)

@video[results/crt/media/box_tip__push_table__traj_s0.mp4](Teacher (left, aligned by object-motion progress) and student (right): closed-jaw pushes, open table, + teacher trajectory (soft); plan tip [1.0, 0.0] over edge 90 deg; held-out goal success 10/12 (0 without a sustained force flag); **this rollout pushes with a sustained force above the 80 N limit**.)
