#!/usr/bin/env bash
# turn clips that really load the wall (wall survey: goal_only median 27 N, functional 2.6 N on successful starts)
set -x
D=scripts/contact_redistribution/demo_video.py
T="--shard 75 --row 103 --teacher results/contact_redistribution/teacher/dexcanvas_9625 --teacher-spec results/wvm/wvm_dexcanvas_9625_general.json --phase 4 --backend physx_cpu --pre 0.45 --post 0.4"
python $D $T --run results/contact_redistribution/plans/cuboid_01_jaw_wall --method goal_only --env-idx 0 --task "turn 90 deg about z, cuboid pivoted against the wall (goal-only plan)" --out results/wvm/demo_yaw_cuboid_wallpivot.mp4
python $D $T --run results/contact_redistribution/plans/cuboid_01_jaw_wall --method functional --env-idx 2 --task "turn 90 deg about z, wall assigned to resist translation (functional plan)" --out results/wvm/demo_yaw_cuboid_wallfunc.mp4
echo DEMOWT_DONE
