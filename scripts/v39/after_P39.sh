#!/usr/bin/env bash
# Phase 3.9 retraining after the P39 play round (PLAN_39.md §4): segments over all Phase 3.8 play + P39 (and P39 alone), tick model l1_39
# (all + P39, fixture yaw in training: --nfix 1), macro model l2_39all_s0 (all + P39 segments, Phase 3.8 recipe), held-out macro-model table
# against the Phase 3.8 macro models. Resumable: every step is skipped when its output exists; training resumes from train_state.json.
set -euo pipefail; cd "$(dirname "$0")/../.."; source "$HOME/miniconda3/etc/profile.d/conda.sh"
PREV="results/phase_3_8/play/A results/phase_3_8/play/B results/phase_3_8/play/C results/phase_3_8/play/D results/phase_3_8/play/E results/phase_3_8/play/E2 results/phase_3_8/play/Ep results/phase_3_8/play/Ep2 results/phase_3_8/play/F results/phase_3_8/play/Fd"
P39=results/phase_3_9/play/P39; SEG=results/phase_3_8/segments
conda activate opman; export PYTHONPATH=src OMP_NUM_THREADS=2 OPLAY_DEVICE=cpu OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json
[ -f $SEG/seg38_39P.npz ] || python scripts/v38/seg38.py --roots $P39 --tag 39P
[ -f $SEG/seg38_39all.npz ] || python scripts/v38/seg38.py --roots $PREV $P39 --tag 39all
echo SEG_DONE
conda activate opman_gpu; export OPLAY_DEVICE=cuda OPLAY_GPU_FRACTION=0.5
[ -f results/phase_3_9/models/l1_39/metrics.json ] || python scripts/v38/train38_l1.py --roots $PREV $P39 --out results/phase_3_9/models/l1_39 --steps 5000 --members 5 --width 512 --seed 0 --nfix 1
echo L1_DONE
[ -f results/phase_3_8/models/l2_39all_s0/model.pt ] || python scripts/v38/gateB38.py train --seg $SEG/seg38_39all.npz --tag 39all_s0 --seed 0 --epochs 120 --loss huber --balance 3
echo L2_DONE
[ -f results/phase_3_9/analysis/gateB_39.json ] || { mkdir -p results/phase_3_9/analysis; python scripts/v38/gateB38.py eval --seg $SEG/seg38_39all.npz --models 39all_s0 38b_all_s0 38b_allprev_s0 --out results/phase_3_9/analysis/gateB_39.json; }
echo AFTER_P39_DONE
