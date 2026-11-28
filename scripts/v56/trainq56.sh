#!/usr/bin/env bash
# Phase 5.6 D1 / D2 model ablations, one at a time on the GPU (skips finished tags: metrics.json). bash scripts/v56/trainq56.sh
set -u; cd "$(dirname "$0")/../.."
export PYTHONPATH=src OPLAY_DEVICE=cuda
ALL=old,T1flip,edge,refine
for spec in "D1_s1 0.25 1" "D2_nat -1 0" "D2_f10 0.10 0" "D2_f40 0.40 0"; do
  set -- $spec
  [ -f results/phase_5_6/models/$1/metrics.json ] && continue
  while [ $(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader) -gt 80 ]; do sleep 20; done
  python scripts/v56/train56.py --tag $1 --face-src $ALL --rest-src $ALL --n 0 --face-frac $2 --seed $3 || echo "$(date +%H:%M:%S) FAILED $1"
done
echo "$(date +%H:%M:%S) TRAINQ56_DONE"
