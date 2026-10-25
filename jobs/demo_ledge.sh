#!/usr/bin/env bash
set -x
python scripts/contact_redistribution/demo_video.py --shard 75 --row 89 --teacher results/contact_redistribution/teacher/dexcanvas_9611 --teacher-spec results/wvm/wvm_dexcanvas_9611.json --run results/contact_redistribution/plans/cube_dc1_jaw_ledge_flipx-90_sw_s1 --method wvm_teacher_WVM --backend physx_cpu --task "tumble 90 deg against a 1.5 cm ledge" --out results/wvm/demo_tumble_ledge.mp4
echo DEMOLEDGE_DONE
