#!/usr/bin/env bash
# Diffusion comparator (identical inputs, encoders, data, risk heads): trained on A-E+E2 segments; evaluated with the ensemble MLP on the same rows.
set -euo pipefail; cd "$(dirname "$0")/../.."; source "$HOME/miniconda3/etc/profile.d/conda.sh"; conda activate opman_gpu; export PYTHONPATH=src OMP_NUM_THREADS=2 OPLAY_DEVICE=cuda OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json
SEG=results/phase_3_8/segments/seg38_fullE2.npz
[ -f results/phase_3_8/models/l2_fullE2_diff_s0/model.pt ] || python scripts/v38/gateB38.py train --seg $SEG --tag fullE2_diff_s0 --seed 0 --epochs 150 --balance 3 --family diff
[ -f results/phase_3_8/models/l2_fullE2_all_s1/model.pt ] || python scripts/v38/gateB38.py train --seg $SEG --tag fullE2_all_s1 --seed 1 --epochs 150 --loss huber --balance 3
python scripts/v38/gateB38.py eval --seg $SEG --models fullE2_all_s0 fullE2_all_s1 fullE2_diff_s0 --out results/phase_3_8/analysis/gateB_fullE2_diff.json
echo DIFF_DONE
