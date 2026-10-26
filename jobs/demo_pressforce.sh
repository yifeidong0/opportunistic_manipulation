#!/usr/bin/env bash
set -x
A="--shard 75 --row 89 --teacher results/contact_redistribution/teacher/dexcanvas_9611 --teacher-spec results/wvm/wvm_dexcanvas_9611.json --run results/contact_redistribution/plans/cube_dc1_jaw_none_flipx-90_p2c_s3 --method wvm_teacher_WVM --backend physx_cpu --plan-npy results/wvm/shift2mm_P.npy --env-idx 3"
python scripts/contact_redistribution/demo_video.py $A --task "tumble, contact shifted +2 mm, position-controlled press" --out results/wvm/demo_press_pos_shift2.mp4
BDEX_PRESS_FORCE=15 BDEX_PRESS_GAIN=0.00002 BDEX_PRESS_PEN_MAX=0.004 BDEX_PRESS_STOP=80 python scripts/contact_redistribution/demo_video.py $A --task "tumble, contact shifted +2 mm, force-regulated press (15 N)" --out results/wvm/demo_press_reg_shift2.mp4
echo DEMOPF_DONE
