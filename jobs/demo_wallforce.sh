#!/usr/bin/env bash
# re-render every clip with a fixture so that wall / corner-wall contact points and forces are drawn; spatula clip from the demonstration plan
set -x
D=scripts/contact_redistribution/demo_video.py
T="--shard 75 --row 103 --teacher results/contact_redistribution/teacher/dexcanvas_9625 --teacher-spec results/wvm/wvm_dexcanvas_9625_general.json --phase 4 --backend physx_cpu --pre 0.45 --post 0.4"
python $D $T --run results/contact_redistribution/plans/cuboid_01_jaw_wall_9625_p2i_s0 --method wvm_teacher_WVM --task "turn 90 deg about z, 12 cm cuboid against a wall" --out results/wvm/demo_yaw_cuboid_wall_teacher.mp4
python $D $T --run results/contact_redistribution/plans/cube_dc1_jaw_corner --method task_informed --task "turn 90 deg about z, corner (two walls)" --out results/wvm/demo_yaw_cube_corner.mp4
python $D $T --run results/contact_redistribution/plans/cuboid_01_jaw_wall_180_p2e_s0 --method goal_only --task "turn 180 deg about z, 12 cm cuboid with a wall (goal-only baseline)" --out results/wvm/demo_yaw180_cuboid_wall.mp4
python $D $T --run results/contact_redistribution/plans/cuboid_01_tool-033_spatula_wall_9625_tdb_s0 --method wvm_teacher_WVM --task "turn 90 deg with a grasped spatula against a wall (demonstration-derived plan)" --out results/wvm/demo_yaw_spatula_wall.mp4
python $D $T --run results/contact_redistribution/plans/cuboid_01_tool-032_knife_wall --method goal_only --task "turn 90 deg with a grasped knife against a wall" --out results/wvm/demo_yaw_knife_wall.mp4
python $D $T --run results/contact_redistribution/plans/cuboid_01_tool-031_spoon_wall_9625_sw_s2 --method goal_only --task "turn 90 deg with a grasped spoon against a wall" --out results/wvm/demo_yaw_spoon_wall.mp4
python $D $T --run results/contact_redistribution/plans/cube_dc1_jaw_none --method goal_only --task "turn 90 deg about z, open table (no fixture)" --out results/wvm/demo_yaw_cube_open.mp4
python $D --shard 75 --row 89 --teacher results/contact_redistribution/teacher/dexcanvas_9611 --teacher-spec results/wvm/wvm_dexcanvas_9611.json --run results/contact_redistribution/plans/cube_dc1_jaw_ledge_flipx-90_sw_s1 --method wvm_teacher_WVM --backend physx_cpu --task "tumble 90 deg against a 1.5 cm ledge" --out results/wvm/demo_tumble_ledge.mp4
python $D --shard 75 --row 89 --teacher results/contact_redistribution/teacher/dexcanvas_9611 --teacher-spec results/wvm/wvm_dexcanvas_9611.json --run results/contact_redistribution/plans/cube_dc1_jaw_corner_flipx-90_sw_s1 --method wvm_teacher_WVM --backend physx_cpu --task "tumble 90 deg in a corner (two walls)" --out results/wvm/demo_tumble_corner.mp4
echo DEMOWF_DONE
