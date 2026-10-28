![](results/crt/fig/roles_box_tip.png)

*Which surface holds which role, as a share of the time with a hand / robot contact (computed from the simulation in the same way for teacher and students). Student columns: the runs selected for the clips below, in the same order.*

@video[results/crt/media/transfer_box_tip.mp4](One teacher, every student of this task: top left the MANO teacher (one force arrow per body, coloured by role, and its role timeline); every other cell one student's best run from the nominal start — green bar: success without a force flag, red: failure and its measured cause; under each panel the student's role timeline and which surface holds the teacher's current role.)

@video[results/crt/teachers/box_tip/teacher.mp4](Teacher: simulated MANO hand, physics, reaches the goal; robust on 88 % of 8 noisy starts. Arrows: measured contact normal forces on the object, per finger; green = table / fixture. Roles at the top: the contact state M_t computed from the simulation.)

@video[results/crt/media/box_tip__hook_table__goal_s0.mp4](Teacher (left, aligned by object-motion progress) and student (right): mounted hook, open table, goal only; plan tip [1.0, 0.0] over edge 90 deg; held-out success 12/12 without a sustained force flag (goal reached with any force: 12/12).)

@video[results/crt/media/box_tip__push_stop__goal_s0.mp4](Teacher (left, aligned by object-motion progress) and student (right): closed-jaw pushes, 12 mm stop beyond the far side, goal only; plan tip [1.0, 0.0] over stop 100 deg; held-out success 12/12 without a sustained force flag (goal reached with any force: 12/12), the student's fixture carries force on 60 % of the frames.)

@video[results/crt/media/box_tip__spatula_stop__wrench_s0.mp4](Teacher (left, aligned by object-motion progress) and student (right): mounted spatula, 12 mm stop, + teacher wrench (C); plan tip [1.0, 0.0] over stop 100 deg; held-out success 12/12 without a sustained force flag (goal reached with any force: 12/12), the student's fixture carries force on 65 % of the frames.)

@video[results/crt/media/box_tip__spatula_table__goal_s0.mp4](Teacher (left, aligned by object-motion progress) and student (right): mounted spatula, open table, goal only; plan tip [1.0, 0.0] over edge 90 deg; held-out success 12/12 without a sustained force flag (goal reached with any force: 12/12).)

@video[results/crt/media/box_tip__rod_stop__all_s0.mp4](Teacher (left, aligned by object-motion progress) and student (right): mounted rod, 12 mm stop, + roles, subgoals, trajectory; plan tip [1.0, 0.0] over stop 100 deg; held-out success 10/12 without a sustained force flag (goal reached with any force: 12/12), the student's fixture carries force on 48 % of the frames.)
