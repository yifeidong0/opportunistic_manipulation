#!/usr/bin/env bash
# re-render the multi-push clips (turns) with the full-plan segment logic; the tumble clips (one push) are unchanged
set -x
D=scripts/contact_redistribution/demo_video.py
T="--shard 75 --row 103 --teacher results/contact_redistribution/teacher/dexcanvas_9625 --teacher-spec results/wvm/wvm_dexcanvas_9625_general.json --phase 4 --backend physx_cpu --pre 0.45 --post 0.4"
python $D $T --run results/contact_redistribution/plans/cube_dc1_jaw_none --method goal_only --task "turn 90 deg about z, open table (no fixture)" --out results/wvm/demo_yaw_cube_open.mp4
python $D $T --run results/contact_redistribution/plans/cube_dc1_jaw_corner --method task_informed --task "turn 90 deg about z, corner (two walls)" --out results/wvm/demo_yaw_cube_corner.mp4
python $D $T --run results/contact_redistribution/plans/cuboid_01_jaw_wall --method goal_only --task "turn 90 deg about z, 12 cm cuboid against a wall" --out results/wvm/demo_yaw_cuboid_wall.mp4
python $D $T --run results/contact_redistribution/plans/cuboid_01_jaw_wall_180_p2e_s0 --method goal_only --task "turn 180 deg about z, 12 cm cuboid with a wall (goal-only baseline)" --out results/wvm/demo_yaw180_cuboid_wall.mp4
echo DEMOTURNS_DONE
