![](results/crt/fig/roles_tile_slot.png)

*Which surface holds which role, as a share of the time with a hand / robot contact (computed from the simulation in the same way for teacher and students). Student columns: the runs selected for the clips below, in the same order.*

@video[results/crt/media/transfer_tile_slot.mp4](One teacher, every student of this task: top left the MANO teacher (one force arrow per body, coloured by role, and its role timeline); every other cell one student's best run from the nominal start — green bar: success without a force flag, red: failure and its measured cause; under each panel the student's role timeline and which surface holds the teacher's current role.)

@video[results/crt/teachers/tile_slot/teacher.mp4](Teacher: simulated MANO hand, physics, reaches the goal; robust on 100 % of 8 noisy starts. Arrows: measured contact normal forces on the object, per finger; green = table / fixture. Roles at the top: the contact state M_t computed from the simulation.)

@video[results/crt/media/tile_slot__toolbox_spatula_hook_jaw__goal_s0.mp4](Teacher (left, aligned by object-motion progress) and student (right): toolbox: bare jaw + spatula + hook, tool changes, open table, goal only; plan slide goal 16 cm {spatula_wide} -> tip [0.0, 1.0] over edge 90 deg {spatula_wide} -> tip [0.0, 1.0] over edge 90 deg {hook_thin_long} -> slide goal 16 cm {hook_thin_long}; held-out success 10/12 without a sustained force flag (goal reached with any force: 10/12).)
