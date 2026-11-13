#!/usr/bin/env bash
# H4 / L1 ablation: global geometry (l1_fullEp2) vs global + contact-local features (l1_fullEp2_local), same data, steps, seed; compared by closed-loop imagination on held-out face rows.
set -euo pipefail; cd "$(dirname "$0")/../.."; source "$HOME/miniconda3/etc/profile.d/conda.sh"; conda activate opman_gpu; export PYTHONPATH=src OMP_NUM_THREADS=2 OPLAY_DEVICE=cuda OPLAY_GPU_FRACTION=0.5 OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json
ROOTS="results/phase_3_8/play/A results/phase_3_8/play/B results/phase_3_8/play/C results/phase_3_8/play/D results/phase_3_8/play/E results/phase_3_8/play/E2 results/phase_3_8/play/Ep results/phase_3_8/play/Ep2"
[ -f results/phase_3_8/models/l1_fullEp2_local/metrics.json ] || python scripts/v38/train38_l1.py --roots $ROOTS --out results/phase_3_8/models/l1_fullEp2_local --steps 4000 --members 5 --width 512 --seed 0 --local
conda activate opman; export OPLAY_DEVICE=cpu OMP_NUM_THREADS=2; SEG=results/phase_3_8/segments/seg38_fullEp2.npz
[ -f results/phase_3_8/analysis/l1imag_fullEp2.json ] || python scripts/v38/l1imag38.py --seg $SEG --wm results/phase_3_8/models/l1_fullEp2 --tag l1_fullEp2 --n 500 --out results/phase_3_8/analysis/l1imag_fullEp2.json
python scripts/v38/l1imag38.py --seg $SEG --wm results/phase_3_8/models/l1_fullEp2_local --tag l1_fullEp2_local --n 500 --out results/phase_3_8/analysis/l1imag_fullEp2_local.json
echo LOCAL_DONE
