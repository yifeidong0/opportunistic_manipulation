#!/usr/bin/env bash
# Phase 5.5b (DECISIONS E15): at 16:00 stop the two refine-seek workers (resumable; finished trials are kept) and start two flip-seek workers on
# unused training ids 1000-1249 (tedge, junc).
set -u; cd "$(dirname "$0")/../.."
until [ $(date +%H%M) -ge 1600 ]; do sleep 60; done
for u in bdex-p55b_rs_refine_1500 bdex-p55b_rs_refine_1750; do systemctl --user stop $u.service; done
SD=results/phase_5_5b/data/starts; OUT=results/phase_5_5b/data/edge
bash scripts/guard/launch.sh p55b_fs3_tedge_1000 4G --env opman -- bash scripts/v55b/genteach55b.sh tedge 1000 1249 2 flipseek $SD $OUT
bash scripts/guard/launch.sh p55b_fs3_junc_1000 4G --env opman -- bash scripts/v55b/genteach55b.sh junc 1000 1249 2 flipseek $SD $OUT
echo "$(date +%H:%M:%S) SWITCH_DONE"
