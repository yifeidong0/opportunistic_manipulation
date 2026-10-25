#!/usr/bin/env bash
# A/B: the old 0.88 cuboid_01 wall yaw plan (pre-v3c executor) re-run on CPU with the v3c force stop (40 N) and without it
set -x
python scripts/dexcanvas/cpu_heldout.py results/contact_redistribution/plans/cuboid_01_jaw_wall goal_only --n 16 --workers 8 && cp results/contact_redistribution/plans/cuboid_01_jaw_wall/cpu_heldout_goal_only.json results/wvm/ab_yaw_forcestop40.json
BDEX_PUSH_FORCE_STOP=1e9 python scripts/dexcanvas/cpu_heldout.py results/contact_redistribution/plans/cuboid_01_jaw_wall goal_only --n 16 --workers 8 && cp results/contact_redistribution/plans/cuboid_01_jaw_wall/cpu_heldout_goal_only.json results/wvm/ab_yaw_forcestop_off.json
BDEX_PUSH_FORCE_STOP=1e9 python scripts/dexcanvas/cpu_heldout.py results/contact_redistribution/plans/cuboid_01_jaw_wall trajectory_only --n 16 --workers 8 && cp results/contact_redistribution/plans/cuboid_01_jaw_wall/cpu_heldout_trajectory_only.json results/wvm/ab_yaw_forcestop_off_traj.json
echo AB_DONE
