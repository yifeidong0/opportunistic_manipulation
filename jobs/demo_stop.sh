#!/usr/bin/env bash
# tumble against a 5 mm stop (extrinsic dexterity): demonstration-derived plan with the fixture requirement, rising-push LP, mixture prior
set -x
R=${1:-cube_dc1_jaw_ledge_flipx-90_stoprprf_s0}; M=${2:-wvm_teacher_WVM}; O=${3:-results/wvm/demo_tumble_stop.mp4}
python scripts/contact_redistribution/demo_video.py --shard 75 --row 89 --teacher results/contact_redistribution/teacher/dexcanvas_9611 --teacher-spec results/wvm/wvm_dexcanvas_9611.json --run results/contact_redistribution/plans/$R --method $M --backend physx_cpu --task "tumble 90 deg by pushing the cube against a 5 mm stop (extrinsic pivot)" --out $O
echo DEMOSTOP_DONE
