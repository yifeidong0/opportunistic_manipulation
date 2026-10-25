#!/usr/bin/env bash
set -x
python scripts/contact_redistribution/demo_video.py --shard 75 --row 89 --teacher results/contact_redistribution/teacher/dexcanvas_9611 --teacher-spec results/wvm/wvm_dexcanvas_9611.json --run results/contact_redistribution/plans/bar_dc2_jaw_none_flipx-90_p2c_s2 --method wvm_task_WVM --backend physx_cpu --task "stand a 15 x 5 x 2.7 cm bar up on its end (tumble 90 deg)" --out results/wvm/demo_tumble_bar.mp4
echo DEMOBAR_DONE
