#!/usr/bin/env bash
set -x
python scripts/contact_redistribution/plan_and_rollout.py --backend cpu --workers 4 --cuboid cube_dc1 --effector tool:033_spatula --wall none --goal flip:x:-90 --K 1 --pop 8 --iters 1 --seed 0 --tag _smoke --heldout 4 --teacher results/contact_redistribution/teacher/dexcanvas_9611 --no-video --methods wvm_teacher_WVM goal_only
python scripts/contact_redistribution/plan_and_rollout.py --backend cpu --workers 4 --cuboid cube_dc1 --effector jaw --wall corner --goal flip:x:-90 --K 1 --pop 8 --iters 1 --seed 0 --tag _smoke --heldout 4 --teacher results/contact_redistribution/teacher/dexcanvas_9611 --no-video --methods wvm_teacher_WVM
python scripts/contact_redistribution/plan_and_rollout.py --backend cpu --workers 4 --cuboid cuboid_01 --effector tool:032_knife --wall wall --K 2 --pop 8 --iters 1 --seed 0 --tag _smoke --heldout 4 --teacher results/contact_redistribution/teacher/dexcanvas_9625 --no-video --methods wvm_teacher_WVM
echo SMOKE_DONE
