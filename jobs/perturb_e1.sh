#!/usr/bin/env bash
python scripts/contact_redistribution/perturb_check.py results/contact_redistribution/plans/cube_dc1_jaw_none_flipx-90_e1_s0 wvm_teacher_WVM --n 16 --workers 8
python scripts/contact_redistribution/perturb_check.py results/contact_redistribution/plans/cube_dc1_jaw_none_flipx-90_e1_s8 wvm_teacher_WVM --n 16 --workers 8
echo PERTE1_DONE
