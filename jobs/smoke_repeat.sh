#!/usr/bin/env bash
python scripts/contact_redistribution/plan_and_rollout.py --backend cpu --workers 4 --cuboid cube_dc1 --effector jaw --wall none --goal flip:x:-180 --K 2 --pop 8 --iters 1 --steps 400 --seed 0 --tag _smokevaxis --heldout 4 --teacher results/contact_redistribution/teacher/dexcanvas_9611 --wvm-phases repeat --v-axis --no-video --methods wvm_teacher_WVM
echo SMOKERP_DONE
