#!/usr/bin/env bash
# D, corrected: contact-gated regulator, gentler integrator (2e-5 m/N/step) and a 4 mm penetration cap (~40 N on the compliant arm)
while systemctl --user is-active --quiet bdex-press-force2; do sleep 20; done
export BDEX_PRESS_GAIN=0.00002 BDEX_PRESS_PEN_MAX=0.004
for F in 8 15 25; do
  for s in 3 8; do
    BDEX_PRESS_FORCE=$F python scripts/contact_redistribution/perturb_check.py results/contact_redistribution/plans/cube_dc1_jaw_none_flipx-90_p2c_s$s wvm_teacher_WVM --n 16 --workers 4
    echo "== F=$F seed=$s done"
  done
done
echo PRESSF3_DONE
