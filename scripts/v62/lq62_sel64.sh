#!/usr/bin/env bash
# Phase 6.2 LAPTOP lane (E64/E65/E67): Table IV (sel64) selection share, seeds 0 -> 1 -> 2 on the same trial file
# docs/cross_effector_wm_6_2/SEL64_SEL_TRIALS_laptop.json (tools 003 005 006 011 013 016). Resumable (finished roots skipped).
#   bash scripts/guard/launch.sh p62_sel64_lap 2G --env opman -- bash scripts/v62/lq62_sel64.sh 18
set -u; cd "$(dirname "$0")/../.."; U=${1:-18}
E=(env P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1)
for s in 0 1 2; do
  echo "$(date '+%m-%d %H:%M:%S') start SEL64_SEL_F62m_s$s"
  "${E[@]}" python scripts/v62/wscheck_sel64.py --method wm --tag "SEL64_SEL_F62m_s$s" --model "results/phase_6_2/models_ws/F62m_s$s" --trials docs/cross_effector_wm_6_2/SEL64_SEL_TRIALS_laptop.json --decisions 16 --contact3 --collect 0 --restore 0 --units "$U"
done
echo LQ62_SEL64_DONE
