#!/usr/bin/env bash
# Pull the workstation's Phase 6.1 data to the laptop (12-01, user; WORKSTATION_61 merge note). Resumable: rerun the same command.
# --ignore-existing never overwrites; rsync writes a temporary file and renames it only when complete (no --partial), so an interrupted run
# never leaves a truncated file under its final name. Checked 12-01 before the first run: root ids disjoint (laptop 10000-10669, workstation
# 50000-51261), 0 colliding job directories (11 256 vs 37 016), per-(cell, task) manifest.json identical on both machines (kept: laptop copy);
# variants.jsonl differs per machine -> the workstation's copies go to results/phase_6_1/ws_side/variants (not merged into the laptop's files).
# Order: rec (outcome-model data) -> branch-store metadata (json / jsonl: budget accounting) -> per-tick arrays -> workstation ledger / state.
#   bash scripts/guard/launch.sh p61_pull_ws 2G --env opman -- bash scripts/v61/pull_ws61.sh
set -u; cd "$(dirname "$0")/../.."
SRC=yif-aloe:Documents/git/opportunistic_manipulation/results/phase_6_1; DST=results/phase_6_1; mkdir -p $DST/ws_side
log() { echo "$(date '+%F %T') pull_ws61: $*"; }
log "stage 1 rec"; rsync -a --ignore-existing --exclude 'variants.jsonl' --info=stats1 "$SRC/data/rec/" $DST/data/rec/ || { log "FAILED rec"; exit 1; }
log "stage 2 br metadata"; rsync -a --ignore-existing -m --include='*/' --include='*.json' --include='*.jsonl' --exclude='*' --info=stats1 "$SRC/data/br/" $DST/data/br/ || { log "FAILED br meta"; exit 1; }
log "stage 3 br arrays"; rsync -a --ignore-existing --info=stats1 "$SRC/data/br/" $DST/data/br/ || { log "FAILED br"; exit 1; }
log "stage 4 side files"; rsync -a -m --include='*/' --include='variants.jsonl' --exclude='*' "$SRC/data/rec/" $DST/ws_side/variants/ && \
  rsync -a "$SRC/ledger.jsonl" "$SRC/state.json" "$SRC/control.json" $DST/ws_side/ && rsync -a "$SRC/snapshots/" $DST/ws_side/snapshots/ || { log "FAILED side"; exit 1; }
log "PULL_DONE"
