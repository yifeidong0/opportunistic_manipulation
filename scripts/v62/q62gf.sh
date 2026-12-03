#!/usr/bin/env bash
# Phase 6.2 goal-free play worker (Table III row "goal-free play", user 12-03 19:05): q62.sh with scripts/v62/gf62.py and its own data root.
set -u; cd "$(dirname "$0")/../.."
export P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OMP_NUM_THREADS=1 PYTHONPATH=src P62_ROOT=${P62_ROOT:-results/phase_6_2/gf}
while [ -f $P62_ROOT/.pause ]; do sleep 30; done
python scripts/v62/gf62.py "$@" || echo "$(date +%H:%M:%S) FAILED $*"
echo "$(date +%H:%M:%S) Q62_DONE"
