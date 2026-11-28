#!/usr/bin/env bash
# Phase 5.5b face-change share sweep, one GPU lane of three (DECISIONS E20). Cells are split round-robin over the lanes: first the N = 20 000
# sweep (face share 50 / 25 / 10 / 3 / 0 %, remainder drawn uniformly from non-face candidates, --g -1), then the N = 10 000 2-D grid (E12, E17).
# Waits while the GPU is above 80 C (the laptop throttles at ~88 C). Finished cells are skipped (metrics.json).
#   bash scripts/v55b/sweepq55b.sh <lane 0..2>
set -u; cd "$(dirname "$0")/../.."
export PYTHONPATH=src
lane=$1; i=0; cells=()
for f in 0.50 0.25 0.10 0.03 0.00; do cells+=("$f -1 20000"); done
for f in 0.25 0.03 0.50 0.00; do for g in 0.30 0.10 0.50; do cells+=("$f $g 10000"); done; done
for c in "${cells[@]}"; do
  if [ $((i % 3)) -eq $lane ]; then
    set -- $c
    while [ $(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader) -gt 80 ]; do sleep 20; done
    OPLAY_DEVICE=cuda python scripts/v55b/grid55b.py cell --f $1 --g $2 --n $3 || echo "$(date +%H:%M:%S) FAILED cell $c"
  fi
  i=$((i+1))
done
echo "$(date +%H:%M:%S) SWEEPQ_DONE $lane"
