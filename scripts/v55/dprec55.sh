#!/usr/bin/env bash
# RecoveryDev55 policy evaluation: from each disturbed start state (scripts/v55/mkstarts55.py), the policy continues with the original goal,
# root reference and remaining tick budget. bash scripts/v55/dprec55.sh <policy.pt> <tag>
set -u; cd "$(dirname "$0")/../.."
export P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OMP_NUM_THREADS=1 PYTHONPATH=src
for task in reorient reposition repose; do
  python scripts/v55/dprun55.py --policy $1 --task $task --start-file "results/phase_5_5/eval/recdev55/starts/start_${task}_*.pt" --tag $2 --out results/phase_5_5/eval/recdev55 || echo "FAILED $task"
done
echo "$(date +%H:%M:%S) DPREC_DONE $2"
