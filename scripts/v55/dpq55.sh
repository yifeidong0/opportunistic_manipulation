#!/usr/bin/env bash
# Phase 5.5 policy rollout queue: bash scripts/v55/dpq55.sh <policy.pt> <tag> <out> "<task>:<roots> ..." [extra dprun55 args]
# Resumable (dprun55 skips roots with root_XXX.json). Pause-aware inside dprun55.
set -u; cd "$(dirname "$0")/../.."
export P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OMP_NUM_THREADS=1 PYTHONPATH=src
pol=$1; tag=$2; out=$3; spec=$4; shift 4
for tr in $spec; do task=${tr%%:*}; roots=${tr#*:}
  python scripts/v55/dprun55.py --policy $pol --task $task --roots $roots --tag $tag --out $out "$@" || echo "$(date +%H:%M:%S) FAILED $task $roots"
done
echo "$(date +%H:%M:%S) DPQ_DONE $tag"
