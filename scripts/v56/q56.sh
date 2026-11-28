#!/usr/bin/env bash
# Phase 5.6 resumable worker: one python process runs the listed roots in order (mpc56x skips roots whose root_XXX.json exists; the JSON is
# written atomically at the end of a trial). Pause-aware (results/phase_5_6/.pause).
#   bash scripts/v56/q56.sh <task> <root,root,...> -- <mpc56x args>
set -u; cd "$(dirname "$0")/../.."
export P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OMP_NUM_THREADS=1 PYTHONPATH=src
task=$1; roots=$2; shift 2; [ "${1:-}" == "--" ] && shift
while [ -f results/phase_5_6/.pause ]; do sleep 30; done
python scripts/v56/mpc56x.py --task $task --roots $roots "$@" || echo "$(date +%H:%M:%S) FAILED $task $roots"
echo "$(date +%H:%M:%S) Q56_DONE $task $roots"
