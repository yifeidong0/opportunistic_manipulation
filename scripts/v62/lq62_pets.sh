#!/usr/bin/env bash
# Phase 6.2 LAPTOP queue (E55, assigned by the workstation 12-02 08:44): PETS-style per-step ensemble closed loop on TEST62, Table I seeds 1-2,
# E18h1_P62_l1mlp_s1 -> s2, same command as the workstation's mpcq62.sh lane "sim" (wscheck61 --method wm, 48 decisions, contact3), models copied
# to results/phase_6_2/models_ws. Resumable (finished trials skipped). bash scripts/guard/launch.sh p62L_pets 1G --env opman -- bash scripts/v62/lq62_pets.sh 6
set -u; cd "$(dirname "$0")/../.."; U=${1:-6}
E=(env P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1)
W=(--trials docs/cross_effector_wm_6_2/TEST62.json --decisions 48 --contact3 --collect 0 --restore 0)
for s in 1 2; do
  echo "$(date '+%m-%d %H:%M:%S') start E18h1_P62_l1mlp_s$s"
  "${E[@]}" python scripts/v61/wscheck61.py --tag "E18h1_P62_l1mlp_s$s" --method wm --model "results/phase_6_2/models_ws/P62_l1mlp_s$s" --units "$U" "${W[@]}"
done
echo LQ62_PETS_DONE
