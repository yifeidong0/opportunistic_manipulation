#!/usr/bin/env bash
# Phase 5.5b: T1 teacher (privileged simulator ranking, multi-scale refinement, hinge selection cost) with --record from sampled start files of
# one family (scripts/v55b/mkstarts55b.py); worker k of K takes every K-th start of each task. Resumable (finished starts are skipped).
#   bash scripts/v55b/teachstarts55b.sh <starts dir> <family> <out dir> <max decisions> <k> <K>
set -u; cd "$(dirname "$0")/../.."
export P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OMP_NUM_THREADS=1 PYTHONPATH=src
sd=$1; fam=$2; out=$3; md=$4; k=$5; K=$6
for task in reorient repose; do
  i=0
  for f in $(ls $sd/$fam/start_${task}_*.pt 2>/dev/null | sort); do
    if [ $((i % K)) -eq $k ]; then
      while [ -f results/phase_5_5/.pause ]; do sleep 30; done
      python scripts/v55/mpc55x.py --task $task --start "$f" --arm sim --pool full --max-decisions $md --refine-multi --sel-cost hinge --tag E_$fam --record --log --out $out || echo "$(date +%H:%M:%S) FAILED $f"
    fi
    i=$((i+1))
  done
done
echo "$(date +%H:%M:%S) TEACHSTARTS_DONE $fam $k/$K"
