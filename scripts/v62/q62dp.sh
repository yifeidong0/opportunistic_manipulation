#!/usr/bin/env bash
# Phase 6.2 Diffusion Policy trial job: scripts/v61/q61.sh with the dp62 entry point (python scripts/v62/dp62.py run <mpc61 args>); a g61:<dir>
# model whose model.pt has family "dp62" is served by dp62.DPPred (K = 8 samples snapped to the feasible pool), any other model as usual.
set -u; cd "$(dirname "$0")/../.."
export P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OMP_NUM_THREADS=1 PYTHONPATH=src
while [ -f results/phase_6_1/.pause ]; do sleep 30; done
python scripts/v62/dp62.py run "$@" || echo "$(date +%H:%M:%S) FAILED $*"
echo "$(date +%H:%M:%S) Q61_DONE"
