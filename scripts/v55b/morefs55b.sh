#!/usr/bin/env bash
# Phase 5.5b: after the held-out collection (p55b_val_*) and the panel reference runs (p55b_panel_*) finish, add six flip-seek workers on
# unused training ids 1250-1499 (data/edge, tag E_<family>; ids are unique within each family directory).
set -u; cd "$(dirname "$0")/../.."
while systemctl --user list-units --all --no-legend | grep -E "p55b_(val|panel)_" | grep -q running; do sleep 30; done
SD=results/phase_5_5b/data/starts; OUT=results/phase_5_5b/data/edge
for fam in tedge junc redge; do for r in "1250 1374" "1375 1499"; do set -- $r; bash scripts/guard/launch.sh p55b_fs2_${fam}_$1 4G --env opman -- bash scripts/v55b/genteach55b.sh $fam $1 $2 2 flipseek $SD $OUT; done; done
echo "$(date +%H:%M:%S) MOREFS_LAUNCHED"
