#!/usr/bin/env bash
python scripts/contact_redistribution/perturb_check.py results/contact_redistribution/plans/cube_dc1_jaw_none_flipx-90_p2c_s0 wvm_teacher_WVM --n 16 --workers 6
python scripts/contact_redistribution/perturb_check.py results/contact_redistribution/plans/cube_dc1_jaw_none_flipx-90_p2c_s1 wvm_task_WVM --n 16 --workers 6
echo PERTURB2_DONE
