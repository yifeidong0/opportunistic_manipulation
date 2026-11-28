#!/usr/bin/env bash
# Phase 5.5b data-scaling test for landing-face prediction: T1 teacher (mpc55x T1 flags) with --record on NEW training roots whose goals need a
# support-face change (odd roots: reorientation = 90 deg tilt, repose = face change + yaw + position). bash scripts/v55b/flipdata55b.sh <task> <first odd root> <last root>
set -u; cd "$(dirname "$0")/../.."
export P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OMP_NUM_THREADS=1 PYTHONPATH=src
task=$1; lo=$2; hi=$3
for r in $(seq $lo 2 $hi); do
  while [ -f results/phase_5_5/.pause ]; do sleep 30; done
  python scripts/v55/mpc55x.py --task $task --roots $r-$r --arm sim --pool full --max-decisions 24 --refine-multi --sel-cost hinge --tag T1flip --record --out results/phase_5_5b/data/flip || echo "FAILED $task $r"
done
echo "$(date +%H:%M:%S) FLIPDATA_DONE $task $lo"
