#!/usr/bin/env bash
# Phase 5.5 Gate 0 reproduction: mpc55 on Phase 5.4 confirmation roots (seed 5290) must reproduce the recorded 5.4 outcomes.
#   bash scripts/v55/repro55.sh <arm-tag> ; arm-tag = sim_full | Full54_full
set -u
export P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OMP_NUM_THREADS=1 PYTHONPATH=src
OUT=results/phase_5_5/eval/repro54
case "$1" in
  sim_full) ARGS=(--arm sim --pool full --tag sim_full) ;;
  Full54_full) ARGS=(--arm wm --pool full --tag Full54_full --model ens52:results/phase_5_4/wm/models/F_hybrid_term_A1) ;;
esac
python scripts/v55/mpc55.py --task reorient --roots 200-203 --seed 5290 --log --out $OUT "${ARGS[@]}"
python scripts/v55/mpc55.py --task repose --roots 201-202 --seed 5290 --log --out $OUT "${ARGS[@]}"
echo REPRO_DONE
