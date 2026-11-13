#!/usr/bin/env bash
# Gate B audit (2026-11-13 18:10): the planners' tick model l1_fullEp2 used a per-shard-file validation split, so ~80 % of the macro model's held-out
# rows (root-level split + 4 held-out contexts) were in its training data. l1_fullEp2_ho = identical data / steps / seed / width with every
# seg38-validation root and held-out context removed (train38_l1 --holdout-seg), then the same closed-loop imagination test on seg38_fullEp2.
# Resumable: training resumes from train_state.json; the imagination output is written atomically and skipped when present.
set -euo pipefail; cd "$(dirname "$0")/../.."; source "$HOME/miniconda3/etc/profile.d/conda.sh"; conda activate opman_gpu; export PYTHONPATH=src OMP_NUM_THREADS=2 OPLAY_DEVICE=cuda OPLAY_GPU_FRACTION=0.5 OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json
ROOTS="results/phase_3_8/play/A results/phase_3_8/play/B results/phase_3_8/play/C results/phase_3_8/play/D results/phase_3_8/play/E results/phase_3_8/play/E2 results/phase_3_8/play/Ep results/phase_3_8/play/Ep2"
[ -f results/phase_3_8/models/l1_fullEp2_ho/metrics.json ] || python scripts/v38/train38_l1.py --roots $ROOTS --out results/phase_3_8/models/l1_fullEp2_ho --steps 4000 --members 5 --width 512 --seed 0 --holdout-seg
echo HO_TRAIN_DONE
conda activate opman; export OPLAY_DEVICE=cpu OMP_NUM_THREADS=2; SEG=results/phase_3_8/segments/seg38_fullEp2.npz
[ -f results/phase_3_8/analysis/l1imag_fullEp2_ho.json ] || python scripts/v38/l1imag38.py --seg $SEG --wm results/phase_3_8/models/l1_fullEp2_ho --tag l1_fullEp2_ho --n 500 --out results/phase_3_8/analysis/l1imag_fullEp2_ho.json
echo HO_DONE
