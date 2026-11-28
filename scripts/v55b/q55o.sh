#!/usr/bin/env bash
# Phase 5.5b resumable chunked ORACLE-MODE queue (scripts/v55b/mpc55o.py) (pause-aware: waits while results/phase_5_5/.pause exists, set by scripts/v55/thermal55.sh).
#   bash scripts/v55/q55.sh <task[,task...]> <lo> <hi> <chunk> -- <mpc55 args...>
# Resume = rerun the same command: mpc55 skips roots whose root_XXX.json exists (written atomically at the end of each trial).
set -u; cd "$(dirname "$0")/../.."
export P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OMP_NUM_THREADS=1 PYTHONPATH=src
tasks=$1; lo=$2; hi=$3; ch=$4; shift 4; [ "${1:-}" == "--" ] && shift
for task in ${tasks//,/ }; do
  args=(); for x in "$@"; do args+=("${x//@TASK@/$task}"); done
  r=$lo
  while [ $r -le $hi ]; do
    while [ -f results/phase_5_5/.pause ]; do sleep 30; done
    e=$((r+ch-1)); [ $e -gt $hi ] && e=$hi
    python scripts/v55b/mpc55o.py --task $task --roots $r-$e "${args[@]}" || echo "$(date +%H:%M:%S) FAILED $task $r-$e"
    r=$((e+1))
  done
  echo "$(date +%H:%M:%S) Q55_TASK_DONE $task"
done
echo "$(date +%H:%M:%S) Q55_DONE"
