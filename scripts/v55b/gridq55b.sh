#!/usr/bin/env bash
# Phase 5.5b data-composition grid queue: build the pooled caches (CPU), then the 12 cells one at a time on the GPU (waits while the GPU is
# above 80 C: the laptop throttles at ~88 C). Resumable: finished cells are skipped (metrics.json), caches are reused.
set -u; cd "$(dirname "$0")/../.."
export PYTHONPATH=src
[ "${1:-0}" == "0" ] && { python scripts/v55b/grid55b.py build || { echo "FAILED build"; exit 1; }; }
while [ ! -f results/phase_5_5b/analysis/grid_pool.json ]; do sleep 20; done
# one lane per invocation: bash gridq55b.sh <lane 0..2> (cells are split round-robin over 3 lanes; run 3 lanes in parallel on the GPU)
lane=${1:-0}; i=0
for f in 0.25 0.03 0.50 0.00; do for g in 0.30 0.10 0.50; do
  if [ $((i % 3)) -eq $lane ]; then
    while [ $(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader) -gt 80 ]; do sleep 20; done
    OPLAY_DEVICE=cuda python scripts/v55b/grid55b.py cell --f $f --g $g || echo "$(date +%H:%M:%S) FAILED cell $f $g"
  fi
  i=$((i+1))
done; done
# size check at N = 20 000 (DECISIONS E17): face-change shares 0 / 3 / 25 % at refinement 30 %, one per lane
f=$(echo "0.00 0.03 0.25" | cut -d" " -f$((lane+1)))
while [ $(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader) -gt 80 ]; do sleep 20; done
OPLAY_DEVICE=cuda python scripts/v55b/grid55b.py cell --f $f --g 0.30 --n 20000 || echo "$(date +%H:%M:%S) FAILED cell $f 0.30 n20000"
echo "$(date +%H:%M:%S) GRIDQ_DONE"
