#!/usr/bin/env bash
# Phase 5.5b: extra oracle-mode (+ --refine-multi, tag OM_face_rm) worker that takes the given Dev55 roots one at a time in the given (descending) order, so it meets the
# ascending q55o workers only at the end; mpc55o skips roots whose root_XXX.json exists (resumable).  bash scripts/v55b/omrev55b.sh <task> <root...>
set -u; cd "$(dirname "$0")/../.."
export P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OMP_NUM_THREADS=1 PYTHONPATH=src
task=$1; shift
for r in "$@"; do
  [ -f results/phase_5_5/eval/dev55/$task/OM_face_rm/root_$r.json ] && continue
  python scripts/v55b/mpc55o.py --task $task --roots $r-$r --arm wm --rank-all --oracle mode --pool full --max-decisions 24 --refine-multi --model pc55b:results/phase_5_5b/models/pc_face --tag OM_face_rm --log --out results/phase_5_5/eval/dev55 || echo "$(date +%H:%M:%S) FAILED $task $r"
done
echo "$(date +%H:%M:%S) OMREV_DONE $task"
