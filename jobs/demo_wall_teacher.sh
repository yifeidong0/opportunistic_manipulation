#!/usr/bin/env bash
set -x
python scripts/contact_redistribution/demo_video.py --shard 75 --row 103 --teacher results/contact_redistribution/teacher/dexcanvas_9625 --teacher-spec results/wvm/wvm_dexcanvas_9625_general.json --phase 4 --backend physx_cpu --pre 0.45 --post 0.4 \
  --run results/contact_redistribution/plans/cuboid_01_jaw_wall_9625_p2i_s0 --method wvm_teacher_WVM --task "turn 90 deg about z, 12 cm cuboid against a wall" --out results/wvm/demo_yaw_cuboid_wall_teacher.mp4
echo DEMOWT_DONE
