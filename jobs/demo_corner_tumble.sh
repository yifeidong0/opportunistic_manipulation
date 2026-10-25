#!/usr/bin/env bash
set -x
python scripts/contact_redistribution/demo_video.py --shard 75 --row 89 --teacher results/contact_redistribution/teacher/dexcanvas_9611 --teacher-spec results/wvm/wvm_dexcanvas_9611.json --run results/contact_redistribution/plans/cube_dc1_jaw_corner_flipx-90_sw_s1 --method wvm_teacher_WVM --backend physx_cpu --task "tumble 90 deg in a corner (two walls)" --out results/wvm/demo_tumble_corner.mp4
echo DEMOCT_DONE
