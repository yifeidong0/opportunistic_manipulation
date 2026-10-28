![](results/crt/fig/roles_box_flip.png)

*Which surface holds which role, as a share of the time with a hand / robot contact (computed from the simulation in the same way for teacher and students). Student columns: the runs selected for the clips below, in the same order.*

@video[results/crt/media/transfer_box_flip.mp4](One teacher, every student of this task: top left the MANO teacher (one force arrow per body, coloured by role, and its role timeline); every other cell one student's best run from the nominal start — green bar: success without a force flag, red: failure and its measured cause; under each panel the student's role timeline and which surface holds the teacher's current role.)

@video[results/crt/teachers/box_flip/teacher.mp4](Teacher: simulated MANO hand, physics, reaches the goal; robust on 100 % of 8 noisy starts. Arrows: measured contact normal forces on the object, per finger; green = table / fixture. Roles at the top: the contact state M_t computed from the simulation.)

@video[results/crt/media/box_flip__push_stops__physics_s0.mp4](Teacher (left, aligned by object-motion progress) and student (right): closed-jaw pushes, two 12 mm stops (staged), + physics teacher (C); plan tip [1.0, 0.0] over stop 100 deg -> tip [1.0, 0.0] over edge 87 deg (53+34); held-out success 12/12 without a sustained force flag (goal reached with any force: 12/12), the student's fixture carries force on 67 % of the frames.)

@video[results/crt/media/box_flip__spatula_stop__all_s0.mp4](Teacher (left, aligned by object-motion progress) and student (right): mounted spatula, 12 mm stop, + roles, subgoals, trajectory; plan tip [1.0, 0.0] over stop 100 deg -> tip [1.0, 0.0] over edge 80 deg; held-out success 12/12 without a sustained force flag (goal reached with any force: 12/12), the student's fixture carries force on 39 % of the frames.)

@video[results/crt/media/box_flip__spatula_table__goal_s0.mp4](Teacher (left, aligned by object-motion progress) and student (right): mounted spatula, open table, goal only; plan tip [0.0, 1.0] over edge 90 deg -> tip [0.0, 1.0] over edge 90 deg; held-out success 12/12 without a sustained force flag (goal reached with any force: 12/12).)

@video[results/crt/media/box_flip__hook_table__roles_s0.mp4](Teacher (left, aligned by object-motion progress) and student (right): mounted hook, open table, + teacher roles; plan tip [0.0, 1.0] over edge 90 deg -> tip [0.0, 1.0] over edge 90 deg; held-out success 10/12 without a sustained force flag (goal reached with any force: 11/12).)

@video[results/crt/media/box_flip__rod_stop__constraints_s0.mp4](Teacher (left, aligned by object-motion progress) and student (right): mounted rod, 12 mm stop, + teacher constraints (C); plan tip [1.0, 0.0] over stop 100 deg -> tip [1.0, 0.0] over edge 80 deg; held-out success 10/12 without a sustained force flag (goal reached with any force: 12/12), the student's fixture carries force on 32 % of the frames.)

@video[results/crt/media/box_flip__push_stop__constraints_s0.mp4](Teacher (left, aligned by object-motion progress) and student (right): closed-jaw pushes, 12 mm stop beyond the far side, + teacher constraints (C); plan tip [1.0, 0.0] over stop 100 deg -> tip [1.0, 0.0] over edge 80 deg; held-out success 6/12 without a sustained force flag (goal reached with any force: 12/12), the student's fixture carries force on 63 % of the frames.)
