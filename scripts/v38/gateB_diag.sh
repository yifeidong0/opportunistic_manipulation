#!/usr/bin/env bash
# Gate B diagnostics on the pilot segments (instructions §9 Gate B): tiny-subset overfit test, Huber-mean loss, mode balance.
set -euo pipefail; cd "$(dirname "$0")/../.."; source "$HOME/miniconda3/etc/profile.d/conda.sh"; conda activate opman_gpu; export PYTHONPATH=src OMP_NUM_THREADS=2 OPLAY_DEVICE=cuda OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json
SEG=results/phase_3_8/segments/seg38_pilot.npz
python scripts/v38/gateB38.py train --seg $SEG --tag diag_overfit_nll --seed 0 --epochs 300 --overfit 256 --loss nll
python scripts/v38/gateB38.py train --seg $SEG --tag diag_overfit_huber --seed 0 --epochs 300 --overfit 256 --loss huber
python scripts/v38/gateB38.py train --seg $SEG --tag pilot_all_huber_s0 --seed 0 --epochs 80 --loss huber
python scripts/v38/gateB38.py train --seg $SEG --tag pilot_all_huber_bal_s0 --seed 0 --epochs 80 --loss huber --balance 3
python scripts/v38/gateB38.py eval --seg $SEG --models pilot_all_s0 pilot_all_huber_s0 pilot_all_huber_bal_s0 --out results/phase_3_8/analysis/gateB_pilot_diag.json
echo DIAG_DONE
