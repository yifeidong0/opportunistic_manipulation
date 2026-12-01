#!/usr/bin/env bash
# Phase 6.2 flow-matching (GiC-style) trial job: scripts/v61/q61.sh with the fmrun62 entry (mpc61 with the fm sampler for o_fm models).
set -u; cd "$(dirname "$0")/../.."
export P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OMP_NUM_THREADS=1 PYTHONPATH=src
while [ -f results/phase_6_1/.pause ]; do sleep 30; done
python scripts/v62/fmrun62.py "$@" || echo "$(date +%H:%M:%S) FAILED $*"
echo "$(date +%H:%M:%S) Q61_DONE"
