#!/usr/bin/env bash
# Data-size curve for L2-38 (Huber mean loss, face balance 3, 400 epochs) on the pilot segments: 25 / 50 / 100 % of the training roots.
set -euo pipefail; cd "$(dirname "$0")/../.."; source "$HOME/miniconda3/etc/profile.d/conda.sh"; conda activate opman_gpu; export PYTHONPATH=src OMP_NUM_THREADS=2 OPLAY_DEVICE=cuda OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json
SEG=results/phase_3_8/segments/seg38_pilot.npz
for f in 0.25 0.5; do [ -f results/phase_3_8/models/l2_pilot_curve_f${f}/model.pt ] || python scripts/v38/gateB38.py train --seg $SEG --tag pilot_curve_f${f} --seed 0 --epochs 400 --loss huber --balance 3 --frac $f; done
for arm in C E; do [ -f results/phase_3_8/models/l2_pilot_${arm}_hb_s0/model.pt ] || python scripts/v38/gateB38.py train --seg $SEG --tag pilot_${arm}_hb_s0 --seed 0 --epochs 400 --loss huber --balance 3 --arms $arm; done
python scripts/v38/gateB38.py eval --seg $SEG --models pilot_curve_f0.25 pilot_curve_f0.5 pilot_all_huber_bal_long_s0 pilot_C_hb_s0 pilot_E_hb_s0 --out results/phase_3_8/analysis/gateB_pilot_curve.json
echo CURVE_DONE
