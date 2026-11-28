#!/usr/bin/env bash
# Phase 5.5b data scaling: after the T1flip collection, retrain the face head with the flip groups (CPU), held-out diagnostics, Dev55 closed loop.
# Resumable: finished model / analysis / trials are skipped.
set -u; cd "$(dirname "$0")/../.."
while systemctl --user list-units --all --no-legend | grep -q "p55b_flip_.*running"; do sleep 30; done
export PYTHONPATH=src OPLAY_DEVICE=cpu OMP_NUM_THREADS=4
d=results/phase_5_5b/models/pc_face_flip
[ -f $d/metrics.json ] || python scripts/v55b/pc55b.py --head face --train-extra results/phase_5_5b/data/flip --cache results/phase_5_5b/data/pc_cache_flip.pt --out $d || { echo "FAILED train"; exit 1; }
python scripts/v55b/pcan55b.py --model $d --out results/phase_5_5b/analysis/pcan_pc_face_flip || echo "FAILED pcan"
for t in reorient reposition repose; do bash scripts/guard/launch.sh p55b_dev_faceflip_$t 5G -- bash scripts/v55b/q55b.sh $t 200 223 12 -- --arm wm --pool full --max-decisions 24 --model pc55b:$d --tag PC_face_flip --log --out results/phase_5_5/eval/dev55; done
echo "$(date +%H:%M:%S) FLIPRETRAIN_DONE"
