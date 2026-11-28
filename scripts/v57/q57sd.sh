#!/usr/bin/env bash
# q57sd.sh: q57s.sh calling scripts/v57/mpc57sd.py (adds the dit57: spec). Phase 5.7 item 4 resumable worker: copy of scripts/v56/q56.sh calling scripts/v57/mpc57s.py (other tool-object systems; --system / --assets /
# --grasp). One python process runs the listed roots in order (mpc57s skips roots whose root_XXX.json exists; the JSON is written atomically at
# the end of a trial). Pause-aware (results/phase_5_7/.pause).
#   bash scripts/v57/q57s.sh <task> <root,root,...> -- --system FB --assets docs/cross_effector_wm_5_7/ASSETS_57.json --grasp 043_phillips_screwdriver:g0 <mpc56x args>
set -u; cd "$(dirname "$0")/../.."
export P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OMP_NUM_THREADS=1 PYTHONPATH=src
task=$1; roots=$2; shift 2; [ "${1:-}" == "--" ] && shift
while [ -f results/phase_5_7/.pause ]; do sleep 30; done
python scripts/v57/mpc57sd.py --task $task --roots $roots "$@" || echo "$(date +%H:%M:%S) FAILED $task $roots"
echo "$(date +%H:%M:%S) Q57S_DONE $task $roots"
