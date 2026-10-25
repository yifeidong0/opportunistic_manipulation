#!/usr/bin/env bash
set -x
python scripts/contact_redistribution/demo_video.py --shard 75 --row 89 --teacher results/contact_redistribution/teacher/dexcanvas_9611 --teacher-spec results/wvm/wvm_dexcanvas_9611.json \
  --run results/contact_redistribution/plans/cube_dc1_jaw_none_flipx-90_p2c_s3 --method wvm_teacher_WVM --backend physx_cpu --task "tumble 90 deg over an edge (plain table)" --out results/wvm/demo_tumble_teacher_s3.mp4
echo DEMOT_DONE
