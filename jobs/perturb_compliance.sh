#!/usr/bin/env bash
python scripts/contact_redistribution/perturb_check.py results/contact_redistribution/plans/cube_dc1_jaw_none_flipx-90_p2c_s3 wvm_teacher_WVM --n 16 --workers 6 --compliance
python scripts/contact_redistribution/perturb_check.py results/contact_redistribution/plans/cube_dc1_jaw_none_flipx-90_p2c_s8 wvm_teacher_WVM --n 16 --workers 6 --compliance
echo PERTC_DONE
