#!/usr/bin/env bash
# Phase 6.1 worker (EXECUTION_61 §8): one collection job = scripts/v61/mpc61.py with the given arguments; finished roots are skipped
# (atomic root_XXXXX.json); pause-aware (results/phase_6_1/.pause). All arguments are passed through.
set -u; cd "$(dirname "$0")/../.."
export P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OMP_NUM_THREADS=1 PYTHONPATH=src
while [ -f results/phase_6_1/.pause ]; do sleep 30; done
python scripts/v61/mpc61.py "$@" || echo "$(date +%H:%M:%S) FAILED $*"
echo "$(date +%H:%M:%S) Q61_DONE"
