#!/usr/bin/env bash
set -x
V=results/wvm
python scripts/contact_redistribution/compose_grid.py --out $V/grid_turn.mp4 --cols 3 --title "One pivot-turn demonstration (DexCanvas 9625) -> six student strategies; green arrows = measured wall force" \
  "$V/demo_yaw_cube_open.mp4:open table: two side pushes" \
  "$V/demo_yaw_cuboid_wall_teacher.mp4:demo constraints: pushes, wall unused" \
  "$V/demo_yaw_cuboid_wallpivot.mp4:pivot against the wall (goal-only)" \
  "$V/demo_yaw_spatula_wall.mp4:spatula + wall (demo constraints)" \
  "$V/demo_yaw_spoon_wall.mp4:spoon + wall (goal-only)" \
  "$V/demo_yaw_knife_wall.mp4:knife push, wall unused (goal-only)"
echo COMPOSE_TURN_DONE
