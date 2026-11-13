#!/usr/bin/env bash
set -euo pipefail; cd "$(dirname "$0")/../.."; source "$HOME/miniconda3/etc/profile.d/conda.sh"; conda activate opman_gpu; export PYTHONPATH=src OMP_NUM_THREADS=2 OPLAY_DEVICE=cuda OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json
SEG=results/phase_3_8/segments/seg38_full.npz
[ -f results/phase_3_8/models/l2_full_all_s0/model.pt ] || python scripts/v38/gateB38.py train --seg $SEG --tag full_all_s0 --seed 0 --epochs 300 --loss huber --balance 3
[ -f results/phase_3_8/models/l2_full_all_s1/model.pt ] || python scripts/v38/gateB38.py train --seg $SEG --tag full_all_s1 --seed 1 --epochs 150 --loss huber --balance 3
for arm in A B C D E; do [ -f results/phase_3_8/models/l2_full_${arm}_s0/model.pt ] || python scripts/v38/gateB38.py train --seg $SEG --tag full_${arm}_s0 --seed 0 --epochs 120 --loss huber --balance 3 --arms $arm; done
[ -f results/phase_3_8/models/l2_full_all_id_s0/model.pt ] || python scripts/v38/gateB38.py train --seg $SEG --tag full_all_id_s0 --seed 0 --epochs 150 --loss huber --balance 3 --idcond
python scripts/v38/gateB38.py eval --seg $SEG --models full_all_s0 full_all_s1 full_A_s0 full_B_s0 full_C_s0 full_D_s0 full_E_s0 full_all_id_s0 pilot_all_huber_bal_long_s0 --out results/phase_3_8/analysis/gateB_full_v0.json
echo L2_FULL_DONE
[ -f results/phase_3_8/models/l1_full/metrics.json ] || python scripts/v38/train38_l1.py --roots results/phase_3_8/play/A results/phase_3_8/play/B results/phase_3_8/play/C results/phase_3_8/play/D results/phase_3_8/play/E --out results/phase_3_8/models/l1_full --steps 4000 --members 5 --width 512 --seed 0
echo L1_FULL_DONE
conda activate opman; export OPLAY_DEVICE=cpu OMP_NUM_THREADS=2
python scripts/v38/l1imag38.py --seg $SEG --wm results/phase_3_8/models/l1_full --tag l1_full --n 500 --out results/phase_3_8/analysis/l1imag_full.json
echo IMAG_FULL_DONE
