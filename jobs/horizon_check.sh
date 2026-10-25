#!/usr/bin/env bash
for s in 1 3; do python scripts/dexcanvas/cpu_heldout.py results/contact_redistribution/plans/cuboid_01_jaw_wall_9625_p2i_s$s wvm_teacher_WVM --n 32 --workers 8 --steps 320 --suffix _h320; done
echo HORIZON_DONE
