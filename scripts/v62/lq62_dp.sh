#!/usr/bin/env bash
# Phase 6.2 LAPTOP queue (E49, assigned by the workstation 12-01 23:28): Diffusion Policy closed loop on TEST62, E19h1_DP62m_s0 -> s1 -> s2,
# models copied to results/phase_6_2/models_ws. Resumable (wscheck61 skips finished trials); outputs results/phase_6_1/checks/E19h1_DP62m_s*.
#   bash scripts/guard/launch.sh p62L_dp 1G --env opman -- bash scripts/v62/lq62_dp.sh 6
set -u; cd "$(dirname "$0")/../.."; U=${1:-6}
E=(env P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1)
for s in 0 1 2; do
  echo "$(date '+%m-%d %H:%M:%S') start E19h1_DP62m_s$s"
  "${E[@]}" python scripts/v62/wscheck_dp62.py --method wm --tag "E19h1_DP62m_s$s" --model "results/phase_6_2/models_ws/DP62m_s$s" --trials docs/cross_effector_wm_6_2/TEST62.json --decisions 48 --contact3 --collect 0 --restore 0 --units "$U"
done
echo LQ62_DP_DONE
