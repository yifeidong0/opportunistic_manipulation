#!/usr/bin/env bash
# D, final setting: contact-gated force regulation, integrator 2e-5 m/N/step, 4 mm cap, force stop only at the 80 N safety limit
while systemctl --user is-active --quiet bdex-press-force3; do sleep 20; done
export BDEX_PRESS_GAIN=0.00002 BDEX_PRESS_PEN_MAX=0.004 BDEX_PRESS_STOP=80
for F in 12 15 20; do
  for s in 3 8; do
    BDEX_PRESS_FORCE=$F python scripts/contact_redistribution/perturb_check.py results/contact_redistribution/plans/cube_dc1_jaw_none_flipx-90_p2c_s$s wvm_teacher_WVM --n 16 --workers 4
    echo "== F=$F seed=$s done"
  done
done
echo PRESSF4_DONE
