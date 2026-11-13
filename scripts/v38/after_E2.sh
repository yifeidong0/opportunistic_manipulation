#!/usr/bin/env bash
# After the model-error-guided recollection round E2: segments with E2, collector comparison E vs E2 (same contexts, matched budget), L2 retrained on A-E+E2 (GPU).
set -euo pipefail; cd "$(dirname "$0")/../.."; source "$HOME/miniconda3/etc/profile.d/conda.sh"; conda activate opman; export PYTHONPATH=src OMP_NUM_THREADS=1 OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json
[ -f results/phase_3_8/segments/seg38_fullE2.npz ] || python scripts/v38/seg38.py --roots results/phase_3_8/play/A results/phase_3_8/play/B results/phase_3_8/play/C results/phase_3_8/play/D results/phase_3_8/play/E results/phase_3_8/play/E2 --tag fullE2
python scripts/v38/gr38.py --root results/phase_3_8/play --arms A B C D E E2 --out results/phase_3_8/analysis/gr38_fullE2.json
echo SEG_E2_DONE
conda activate opman_gpu; export OMP_NUM_THREADS=2 OPLAY_DEVICE=cuda; SEG=results/phase_3_8/segments/seg38_fullE2.npz
[ -f results/phase_3_8/models/l2_fullE2_all_s0/model.pt ] || python scripts/v38/gateB38.py train --seg $SEG --tag fullE2_all_s0 --seed 0 --epochs 150 --loss huber --balance 3
[ -f results/phase_3_8/models/l2_fullE2_E2only_s0/model.pt ] || python scripts/v38/gateB38.py train --seg $SEG --tag fullE2_E2only_s0 --seed 0 --epochs 120 --loss huber --balance 3 --arms E2
python scripts/v38/gateB38.py eval --seg $SEG --models fullE2_all_s0 fullE2_E2only_s0 full_all_s0 full_E_s0 --out results/phase_3_8/analysis/gateB_fullE2.json
echo L2_E2_DONE
