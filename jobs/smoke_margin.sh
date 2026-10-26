#!/usr/bin/env bash
python scripts/contact_redistribution/plan_and_rollout.py --backend cpu --workers 4 --cuboid cuboid_01 --effector tool:031_spoon --wall wall --K 2 --pop 8 --iters 1 --steps 320 --seed 0 --tag _smokemargin --heldout 4 --teacher results/contact_redistribution/teacher/dexcanvas_9625 --wvm-rank margin --no-video --methods wvm_teacher_WVM
echo SMOKEM_DONE
