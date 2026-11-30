#!/usr/bin/env bash
# Phase 6.2 coverage-driven play worker (docs/cross_effector_wm_6_2/EXECUTION_62.md §2.2): one job = scripts/v62/cov62.py (= scripts/v61/mpc61.py
# with the coverage hooks); finished roots are skipped (atomic root_XXXXX.json); pause-aware (results/phase_6_2/cov/.pause). Arguments pass through.
set -u; cd "$(dirname "$0")/../.."
export P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OMP_NUM_THREADS=1 PYTHONPATH=src
while [ -f results/phase_6_2/cov/.pause ]; do sleep 30; done
python scripts/v62/cov62.py "$@" || echo "$(date +%H:%M:%S) FAILED $*"
echo "$(date +%H:%M:%S) Q62_DONE"
