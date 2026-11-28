#!/usr/bin/env bash
# Phase 5.5b learning curve of the planning-consistent face model (CPU): 25 % / 50 % of the training decision groups (hash-random subset,
# face-change oversampling kept), then held-out diagnostics (pcan55b) for the subsets and the full model. Resumable: finished models are skipped.
set -u; cd "$(dirname "$0")/../.."
export PYTHONPATH=src OPLAY_DEVICE=cpu OMP_NUM_THREADS=3
for n in 415 830; do
  d=results/phase_5_5b/models/curve_g$n
  [ -f $d/metrics.json ] || python scripts/v55b/pc55b.py --head face --subset $n --keep-face-frac --out $d || echo "FAILED train $n"
  python scripts/v55b/pcan55b.py --model $d --out results/phase_5_5b/analysis/pcan_curve_g$n || echo "FAILED pcan $n"
done
python scripts/v55b/pcan55b.py --model results/phase_5_5b/models/pc_face --out results/phase_5_5b/analysis/pcan_pc_face || echo "FAILED pcan full"
echo "$(date +%H:%M:%S) CURVE_DONE"
