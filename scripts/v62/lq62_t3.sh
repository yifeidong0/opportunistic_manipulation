#!/usr/bin/env bash
# Phase 6.2 LAPTOP lane (user request E59, 12-02): Table III L300 pair on ALL FIVE TEST62 splits. Resumes the workstation's tags
# E31h1_F62t3_<scheme>_L300_s0 (its in_domain / unseen_combination trials copied here, so only the other three splits run); models copied
# read-only from the workstation to results/phase_6_2/models_ws. Same controller as the workstation's E31h1 runs (wscheck_fm62, H = 1, 48 decisions).
#   bash scripts/guard/launch.sh p62L_t3cov 1G --env opman -- bash scripts/v62/lq62_t3.sh cov 5
#   bash scripts/guard/launch.sh p62L_t3ours 1G --env opman -- bash scripts/v62/lq62_t3.sh ours 4      (start >= 20 s apart: control.json race)
set -u; cd "$(dirname "$0")/../.."; S=$1; U=${2:-4}; T="E31h1_F62t3_${S}_L300_s0"
E=(env P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1)
echo "$(date '+%m-%d %H:%M:%S') start $T"
"${E[@]}" python scripts/v62/wscheck_fm62.py --method wm --tag "$T" --model "results/phase_6_2/models_ws/F62t3_${S}_L300_s0" --trials docs/cross_effector_wm_6_2/TEST62.json --decisions 48 --contact3 --collect 0 --restore 0 --units "$U"
echo "LQ62_T3_${S}_DONE"
