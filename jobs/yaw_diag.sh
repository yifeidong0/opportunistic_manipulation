#!/usr/bin/env bash
# why does the current planner fail cuboid_01 wall yaw where the pre-v3 planner found 0.88? goal_only at the old budget, CPU pool, with and without the force stop
set -x
python scripts/contact_redistribution/plan_and_rollout.py --backend cpu --workers 6 --cuboid cuboid_01 --effector jaw --wall wall --K 2 --pop 64 --iters 6 --seed 0 --tag _diag_fs40 --no-video --methods goal_only
BDEX_PUSH_FORCE_STOP=1e9 python scripts/contact_redistribution/plan_and_rollout.py --backend cpu --workers 6 --cuboid cuboid_01 --effector jaw --wall wall --K 2 --pop 64 --iters 6 --seed 0 --tag _diag_fsoff --no-video --methods goal_only
echo DIAG_DONE
