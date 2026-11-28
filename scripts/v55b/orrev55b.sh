#!/usr/bin/env bash
# Phase 5.5b: generic extra oracle worker (descending roots) for a Dev55 oracle arm.  bash scripts/v55b/orrev55b.sh <task> <tag> <oracle face|mode> <extra flags or -> <root...>
set -u; cd "$(dirname "$0")/../.."
export P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OMP_NUM_THREADS=1 PYTHONPATH=src
task=$1; tag=$2; orc=$3; extra=$4; shift 4; [ "$extra" == "-" ] && extra=""
for r in "$@"; do
  [ -f results/phase_5_5/eval/dev55/$task/$tag/root_$r.json ] && continue
  python scripts/v55b/mpc55o.py --task $task --roots $r-$r --arm wm --rank-all --oracle $orc --pool full --max-decisions 24 $extra --model pc55b:results/phase_5_5b/models/pc_face --tag $tag --log --out results/phase_5_5/eval/dev55 || echo "$(date +%H:%M:%S) FAILED $task $r"
done
echo "$(date +%H:%M:%S) ORREV_DONE $task $tag"
