#!/usr/bin/env bash
set -euo pipefail; cd "$(dirname "$0")/../.."; source "$HOME/miniconda3/etc/profile.d/conda.sh"; conda activate opman_gpu; export PYTHONPATH=src OMP_NUM_THREADS=2 OPLAY_DEVICE=cuda OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json
SEG=results/phase_3_8/segments/seg38_full.npz
for arm in A B C D E; do [ -f results/phase_3_8/models/l2_full_${arm}_s1/model.pt ] || python scripts/v38/gateB38.py train --seg $SEG --tag full_${arm}_s1 --seed 1 --epochs 120 --loss huber --balance 3 --arms $arm; done
python scripts/v38/gateB38.py eval --seg $SEG --models full_A_s0 full_B_s0 full_C_s0 full_D_s0 full_E_s0 full_A_s1 full_B_s1 full_C_s1 full_D_s1 full_E_s1 --out results/phase_3_8/analysis/gateB_full_arms.json
echo ARMS_S1_DONE
