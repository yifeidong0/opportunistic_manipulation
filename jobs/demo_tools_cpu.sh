#!/usr/bin/env bash
set -x
T="--shard 75 --row 103 --teacher results/contact_redistribution/teacher/dexcanvas_9625 --teacher-spec results/wvm/wvm_dexcanvas_9625_general.json --phase 4 --backend physx_cpu --pre 0.45 --post 0.4"
python scripts/contact_redistribution/demo_video.py $T --run results/contact_redistribution/plans/cuboid_01_tool-031_spoon_wall_9625_sw_s2 --method goal_only --task "turn 90 deg with a grasped spoon against a wall" --out results/wvm/demo_yaw_spoon_wall.mp4
python scripts/contact_redistribution/demo_video.py $T --run results/contact_redistribution/plans/cuboid_01_tool-033_spatula_wall_9625_sw_s0 --method goal_only --task "turn 90 deg with a grasped spatula against a wall" --out results/wvm/demo_yaw_spatula_wall.mp4
echo DEMOTC_DONE
