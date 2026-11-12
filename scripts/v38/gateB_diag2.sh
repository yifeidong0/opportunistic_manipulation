#!/usr/bin/env bash
set -euo pipefail; cd "$(dirname "$0")/../.."; source "$HOME/miniconda3/etc/profile.d/conda.sh"; conda activate opman_gpu; export PYTHONPATH=src OMP_NUM_THREADS=2 OPLAY_DEVICE=cuda OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json
SEG=results/phase_3_8/segments/seg38_pilot.npz
[ -f results/phase_3_8/models/l2_diag_overfit_huber3k/model.pt ] || python scripts/v38/gateB38.py train --seg $SEG --tag diag_overfit_huber3k --seed 0 --epochs 3000 --overfit 256 --loss huber
[ -f results/phase_3_8/models/l2_pilot_all_huber_bal_long_s0/model.pt ] || python scripts/v38/gateB38.py train --seg $SEG --tag pilot_all_huber_bal_long_s0 --seed 0 --epochs 400 --loss huber --balance 3
[ -f results/phase_3_8/models/l2_pilot_all_huber_bal_long_s1/model.pt ] || python scripts/v38/gateB38.py train --seg $SEG --tag pilot_all_huber_bal_long_s1 --seed 1 --epochs 400 --loss huber --balance 3
python scripts/v38/gateB38.py eval --seg $SEG --models pilot_all_s0 pilot_all_huber_bal_s0 pilot_all_huber_bal_long_s0 pilot_all_huber_bal_long_s1 --out results/phase_3_8/analysis/gateB_pilot_diag2.json
echo DIAG2_DONE
