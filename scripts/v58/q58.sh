#!/usr/bin/env bash
# Phase 5.8 resumable closed-loop worker (copy of scripts/v56/q56.sh calling scripts/v58/runner58.py): one python process runs the listed roots
# in order; finished roots (atomic root_XXX.json) are skipped. Pause-aware (results/phase_5_8/.pause).
#   bash scripts/v58/q58.sh <task> <root,root,...> -- <mpc56x args>
set -u; cd "$(dirname "$0")/../.."
export P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OMP_NUM_THREADS=1 PYTHONPATH=src
task=$1; roots=$2; shift 2; [ "${1:-}" == "--" ] && shift
while [ -f results/phase_5_8/.pause ]; do sleep 30; done
python scripts/v58/runner58.py --task $task --roots $roots "$@" || echo "$(date +%H:%M:%S) FAILED $task $roots"
echo "$(date +%H:%M:%S) Q58_DONE $task $roots"
