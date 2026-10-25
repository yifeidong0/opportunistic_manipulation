#!/usr/bin/env bash
set -x
python scripts/contact_redistribution/demo_video.py --shard 75 --row 74 --teacher results/contact_redistribution/teacher/dexcanvas_9596 --teacher-spec results/wvm/wvm_dexcanvas_9596_yaw.json \
  --run results/contact_redistribution/plans/cuboid_01_jaw_wall_p2_s0 --method goal_only --backend physx_cpu --task "turn 90 deg about z with a wall" --pre 0.3 --post 0.3 --out results/wvm/demo_yaw_test.mp4
echo DEMOY_DONE
