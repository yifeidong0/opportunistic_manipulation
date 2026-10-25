#!/usr/bin/env bash
# side-by-side demos across tasks / objects / fixtures (CPU render)
set -x
D=scripts/contact_redistribution/demo_video.py
python $D --shard 75 --row 89 --teacher results/contact_redistribution/teacher/dexcanvas_9611 --teacher-spec results/wvm/wvm_dexcanvas_9611.json --run results/contact_redistribution/plans/cube_dc1_jaw_none_flipx-90_p2c_s0 --method wvm_teacher_WVM --backend physx_cpu --task "tumble 90 deg over an edge, plain table" --out results/wvm/demo_tumble_teacher_s0.mp4
python $D --shard 75 --row 74 --teacher results/contact_redistribution/teacher/dexcanvas_9596 --teacher-spec results/wvm/wvm_dexcanvas_9596_yaw.json --run results/contact_redistribution/plans/cube_dc1_jaw_none --method goal_only --backend physx_cpu --task "turn 90 deg about z, open table (no fixture)" --pre 0.3 --post 0.3 --out results/wvm/demo_yaw_cube_open.mp4
python $D --shard 75 --row 74 --teacher results/contact_redistribution/teacher/dexcanvas_9596 --teacher-spec results/wvm/wvm_dexcanvas_9596_yaw.json --run results/contact_redistribution/plans/cube_dc1_jaw_corner --method task_informed --backend physx_cpu --task "turn 90 deg about z, corner (two walls)" --pre 0.3 --post 0.3 --out results/wvm/demo_yaw_cube_corner.mp4
python $D --shard 75 --row 74 --teacher results/contact_redistribution/teacher/dexcanvas_9596 --teacher-spec results/wvm/wvm_dexcanvas_9596_yaw.json --run results/contact_redistribution/plans/cuboid_01_jaw_wall --method goal_only --backend physx_cpu --task "turn 90 deg about z, 12 cm cuboid against a wall" --pre 0.3 --post 0.3 --out results/wvm/demo_yaw_cuboid_wall.mp4
echo DEMOSET_DONE
