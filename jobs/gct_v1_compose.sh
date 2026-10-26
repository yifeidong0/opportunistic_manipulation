#!/usr/bin/env bash
set -x
V=results/gct/media
python scripts/contact_redistribution/compose_grid.py --out $V/v1_grid_tumble.mp4 --cols 2 --title "One tumble demonstration (DexCanvas 9611) -> four student strategies; green arrows = measured fixture force" \
  "$V/v1_tumble_press.mp4:far-edge press (demo constraints)" \
  "$V/v1_tumble_stop.mp4:push into a 5 mm stop (demo constraints)" \
  "$V/v1_tumble_bar.mp4:flat bar onto its side (task constraints)" \
  "$V/v1_tumble_task.mp4:far-edge press (task constraints)"
