#!/usr/bin/env bash
# GPU chain after seg38_pilot exists: L2-38 per collector arm (matched, 2 seeds) + pooled + id-conditioned control; then L1-38 on all pilot ticks.
set -euo pipefail
cd "$(dirname "$0")/../.."
source "$HOME/miniconda3/etc/profile.d/conda.sh"; conda activate opman_gpu; export PYTHONPATH=src OMP_NUM_THREADS=2 OPLAY_DEVICE=cuda OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json
SEG=results/phase_3_8/segments/seg38_pilot.npz
for s in 0 1; do
  for arm in A B C D E; do
    [ -f results/phase_3_8/models/l2_pilot_${arm}_s${s}/model.pt ] || python scripts/v38/gateB38.py train --seg $SEG --tag pilot_${arm}_s${s} --seed $s --arms $arm --epochs 80
  done
  [ -f results/phase_3_8/models/l2_pilot_all_s${s}/model.pt ] || python scripts/v38/gateB38.py train --seg $SEG --tag pilot_all_s${s} --seed $s --epochs 80
done
[ -f results/phase_3_8/models/l2_pilot_all_id_s0/model.pt ] || python scripts/v38/gateB38.py train --seg $SEG --tag pilot_all_id_s0 --seed 0 --epochs 80 --idcond
python scripts/v38/gateB38.py eval --seg $SEG --models pilot_A_s0 pilot_B_s0 pilot_C_s0 pilot_D_s0 pilot_E_s0 pilot_A_s1 pilot_B_s1 pilot_C_s1 pilot_D_s1 pilot_E_s1 pilot_all_s0 pilot_all_s1 pilot_all_id_s0 --out results/phase_3_8/analysis/gateB_pilot_v0.json
echo L2_DONE
python scripts/v38/train38_l1.py --roots results/phase_3_8/play/A results/phase_3_8/play/B results/phase_3_8/play/C results/phase_3_8/play/D results/phase_3_8/play/E --out results/phase_3_8/models/l1_pilot --steps 3000 --members 5 --width 512 --seed 0
echo L1_DONE
