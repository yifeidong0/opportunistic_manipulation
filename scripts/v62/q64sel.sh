#!/usr/bin/env bash
# Phase 6.2 Table IV (E64) trial job: scripts/v61/q61.sh with the entry scripts/v62/sel64.py run, with the fmrun62 patches (D1: FM sampler for o_fm models) (configuration-independent task identity, support from the suite field).
set -u; cd "$(dirname "$0")/../.."
export P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OMP_NUM_THREADS=1 PYTHONPATH=src
while [ -f results/phase_6_1/.pause ]; do sleep 30; done
python -c 'import runpy, sys; sys.path.insert(0, "scripts/v62"); import fmrun62; sys.argv = ["scripts/v62/sel64.py"] + sys.argv[1:]; runpy.run_path("scripts/v62/sel64.py", run_name="__main__")' run "$@" || echo "$(date +%H:%M:%S) FAILED $*"
echo "$(date +%H:%M:%S) Q61_DONE"
