#!/usr/bin/env bash
# Phase 4.2 offline evaluation of every finished cell (results/phase_4_2/models/*/metrics.json) on the Phase 4.1 promotion and test sets
# (scripts/v41/gate41.py, tags D_x<f>_s<seed> / D_c<C>_s<seed>; records in results/phase_4_1/analysis/gate/<set>__<tag>.json). Resumable.
#   scripts/guard/launch.sh q42_eval 10G -- env PYTHONPATH=src OPLAY_DEVICE=cpu OMP_NUM_THREADS=4 bash scripts/v42/eval42.sh [promo|test]
cd "$(dirname "$0")/../.."; set=${1:-promo}; args=()
for d in results/phase_4_2/models/*/; do n=$(basename "$d"); [ -f "$d/metrics.json" ] && [ ! -f "results/phase_4_1/analysis/gate/${set}__${n}.json" ] && args+=("$n=$d"); done
[ ${#args[@]} -eq 0 ] && { echo "[eval42] nothing to evaluate on $set"; exit 0; }
echo "[eval42] $(date '+%H:%M:%S') set $set: ${args[*]}"; python scripts/v41/gate41.py --set "$set" --models "${args[@]}" $( [ "$set" = test ] && echo --baselines )
