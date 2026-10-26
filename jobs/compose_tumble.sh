#!/usr/bin/env bash
set -x
V=results/wvm
python scripts/contact_redistribution/compose_grid.py --out $V/grid_tumble.mp4 --cols 2 --title "One tumble demonstration (DexCanvas 9611) -> four student strategies; green arrows = measured fixture force" \
  "$V/demo_tumble_teacher_s3.mp4:far-edge press (demo constraints)" \
  "$V/demo_tumble_stop.mp4:push into a 5 mm stop (demo constraints)" \
  "$V/demo_tumble_bar.mp4:flat bar onto its side (task constraints)" \
  "$V/demo_tumble_s1.mp4:far-edge press (task constraints)"
echo COMPOSE_TUMBLE_DONE
