![](results/crt/fig/roles_box_flip.png)

*Which surface holds which role, as a share of the time with a hand / robot contact (computed from the simulation in the same way for teacher and students). Student columns: the runs selected for the clips below, in the same order.*

@video[results/crt/teachers/box_flip/teacher.mp4](Teacher: simulated MANO hand, physics, reaches the goal; robust on 100 % of 8 noisy starts. Arrows: measured contact normal forces on the object, per finger; green = table / fixture. Roles at the top: the contact state M_t computed from the simulation.)

@video[results/crt/media/box_flip__push_stop__goal_s0.mp4](Teacher (left, aligned by object-motion progress) and student (right): closed-jaw pushes, 12 mm stop beyond the far side, goal only; plan tip [1.0, 0.0] over stop 100 deg -> tip [1.0, 0.0] over edge 80 deg; held-out success 5/12 without a sustained force flag (goal reached with any force: 12/12), the student's fixture carries force on 40 % of the frames.)
