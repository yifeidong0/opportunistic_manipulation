#!/usr/bin/env bash
while systemctl --user is-active --quiet bdex-demo-tumble; do sleep 10; done
python scripts/contact_redistribution/perturb_check.py results/contact_redistribution/plans/cube_dc1_jaw_none_flipx-90_p2_s1 wvm_task_WVM --n 16 --workers 8
echo PERTURB_DONE
