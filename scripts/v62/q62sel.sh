#!/usr/bin/env bash
# Phase 6.2 Table IV trial job: scripts/v61/q61.sh with the entry scripts/v62/sel62.py run (configuration-independent task identity, support from the suite field).
set -u; cd "$(dirname "$0")/../.."
export P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OMP_NUM_THREADS=1 PYTHONPATH=src
while [ -f results/phase_6_1/.pause ]; do sleep 30; done
python scripts/v62/sel62.py run "$@" || echo "$(date +%H:%M:%S) FAILED $*"
echo "$(date +%H:%M:%S) Q61_DONE"
