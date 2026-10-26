#!/usr/bin/env bash
# D: force-regulated loading. Re-evaluate the two best nominal tumble presses (p2c seeds 3, 8) under the perturbation set with the
# regulator on at three target forces; the plans are unchanged (only the execution differs).
for F in 10 20 30; do
  for s in 3 8; do
    BDEX_PRESS_FORCE=$F python scripts/contact_redistribution/perturb_check.py results/contact_redistribution/plans/cube_dc1_jaw_none_flipx-90_p2c_s$s wvm_teacher_WVM --n 16 --workers 4
    echo "== F=$F seed=$s done"
  done
done
echo PRESSF_DONE
