#!/usr/bin/env bash
# Phase 5.5 sealed Test55 queue (DECISIONS D20): roots 500-595 in increasing chunks of 6, the three tasks inside each chunk, so that every arm
# builds the same common prefix. Resumable (finished trials skipped). Pause-aware.
#   bash scripts/v55/test55q.sh mpc  <tag> "<mpc55 args>"     (frozen T0 runner)
#   bash scripts/v55/test55q.sh mpcx <tag> "<mpc55x args>"    (T1 / 24-decision runner)
#   bash scripts/v55/test55q.sh dp   <tag> <policy.pt>
set -u; cd "$(dirname "$0")/../.."
export P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OMP_NUM_THREADS=1 PYTHONPATH=src
kind=$1; tag=$2; arg=$3; first=${4:-500}; step=${5:-6}; O=results/phase_5_5/eval/test55          # optional 4th/5th args: first chunk start and stride (two workers: 500 12 and 506 12)
for lo in $(seq $first $step 595); do hi=$((lo+5))
  for task in reorient reposition repose; do
    while [ -f results/phase_5_5/.pause ]; do sleep 30; done
    case $kind in
      mpc)  python scripts/v55/mpc55.py --task $task --roots $lo-$hi --tag $tag --log --out $O $arg || echo "FAILED $tag $task $lo" ;;
      mpcx) python scripts/v55/mpc55x.py --task $task --roots $lo-$hi --tag $tag --log --out $O $arg || echo "FAILED $tag $task $lo" ;;
      dp)   python scripts/v55/dprun55.py --policy $arg --task $task --roots $lo-$hi --tag $tag --out $O || echo "FAILED $tag $task $lo" ;;
    esac
  done
  echo "$(date +%H:%M:%S) TEST55 $tag chunk $lo-$hi done"
done
echo "$(date +%H:%M:%S) TEST55_DONE $tag"
