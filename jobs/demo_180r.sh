#!/usr/bin/env bash
set -x
D=scripts/contact_redistribution/demo_video.py
python $D --shard 75 --row 74 --teacher results/contact_redistribution/teacher/dexcanvas_9596 --teacher-spec results/wvm/wvm_dexcanvas_9596_yaw.json --backend physx_cpu --pre 0.3 --post 0.3 --run results/contact_redistribution/plans/cuboid_01_jaw_wall_180_p2e_s0 --method goal_only --task "turn 180 deg about z, 12 cm cuboid with a wall (goal-only baseline)" --out results/wvm/demo_yaw180_cuboid_wall.mp4
echo DEMO180R_DONE
