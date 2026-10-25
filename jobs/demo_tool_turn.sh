#!/usr/bin/env bash
set -x
T="--shard 75 --row 103 --teacher results/contact_redistribution/teacher/dexcanvas_9625 --teacher-spec results/wvm/wvm_dexcanvas_9625_general.json --phase 4 --backend physx_cpu --pre 0.45 --post 0.4"
python scripts/contact_redistribution/demo_video.py $T --run results/contact_redistribution/plans/cuboid_01_tool-032_knife_wall --method goal_only --task "turn 90 deg with a grasped knife against a wall" --out results/wvm/demo_yaw_knife_wall.mp4
python scripts/contact_redistribution/demo_video.py $T --run results/contact_redistribution/plans/cuboid_01_tool-031_spoon_wall --method functional --task "turn 90 deg with a grasped spoon against a wall" --out results/wvm/demo_yaw_spoon_wall.mp4
echo DEMOTOOL_DONE
