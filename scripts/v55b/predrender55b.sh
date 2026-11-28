#!/usr/bin/env bash
# Phase 5.5b: render the prediction-ghost grid (spec from scripts/v55b/predvid55b.py) after the bifurcation renders finish.
set -u; cd "$(dirname "$0")/../.."
export P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OMP_NUM_THREADS=1 PYTHONPATH=src
while systemctl --user is-active --quiet bdex-p55b_bifrender2; do sleep 10; done
[ -f results/phase_5_5b/videos/wm_face_predictions.mp4 ] || python scripts/v55b/vid55b.py grid --spec results/phase_5_5b/videos/pred/spec_pred.json --out results/phase_5_5b/videos/wm_face_predictions.mp4 || echo "FAILED render pred"
echo "$(date +%H:%M:%S) PREDRENDER_DONE"
