#!/usr/bin/env bash
# seed-0 arms were planned with the first (LP-direction) WVM prior; recompute the WVM arms with the V-direction prior once both queues are done
while systemctl --user is-active --quiet bdex-queue-p2-yaw || systemctl --user is-active --quiet bdex-queue-p2-tumble; do sleep 60; done
rm -f results/contact_redistribution/plans/cuboid_01_jaw_wall_p2_s0/wvm_*_WVM_wvm.json results/contact_redistribution/plans/cube_dc1_jaw_none_flipx-90_p2_s0/wvm_*_WVM_wvm.json
scripts/guard/launch.sh p2_yaw_s0b 6G --env bball --wait -- python scripts/contact_redistribution/plan_and_rollout.py --backend cuda --cuboid cuboid_01 --effector jaw --wall wall --K 2 --pop 32 --iters 6 --seed 0 --tag _p2_s0 --no-video --methods wvm_task_V wvm_task_VM wvm_task_WVM wvm_teacher_V wvm_teacher_VM wvm_teacher_WVM wvm_shuffled_WVM goal_only
BDEX_WORKERS=6  scripts/guard/launch.sh p2_tumble_s0b 8G  --wait -- python scripts/contact_redistribution/plan_and_rollout.py --backend cpu --workers 6  --cuboid cube_dc1 --effector jaw --wall none --goal flip:x:-90 --K 1 --pop 32 --iters 6 --seed 0 --tag _p2_s0 --teacher results/contact_redistribution/teacher/dexcanvas_9611 --no-video --methods wvm_task_V wvm_task_VM wvm_task_WVM wvm_teacher_V wvm_teacher_VM wvm_teacher_WVM wvm_shuffled_WVM goal_only
echo RERUN_DONE
