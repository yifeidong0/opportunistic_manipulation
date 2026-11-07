#!/usr/bin/env bash
# Phase 2.15 models from scratch, in order: (1) world model on the GPU (opman_gpu, no --init), (2) V data from the same play, (3) V ensemble on the GPU.
# Resumable: each step is skipped when its output exists. Usage: scripts/v215/models215.sh [steps]
set -euo pipefail; cd "$(dirname "$0")/../.."; STEPS="${1:-6000}"
source ~/miniconda3/etc/profile.d/conda.sh; conda activate opman; python scripts/v215/wmdata215.py
ROOTS=$(ls -d results/phase_2_15/wmdata/*_s* | tr '\n' ' ')
conda activate opman_gpu; export OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OPLAY_DEVICE=cuda OPLAY_THREADS=4 PYTHONPATH=src PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
if [[ ! -f results/phase_2_15/wm/w215/ensemble.pt ]]; then python -m opportunistic_play.models.train28 --roots $ROOTS --out results/phase_2_15/wm/w215 --steps "$STEPS" --seed 0; fi
conda activate opman; export OPLAY_DEVICE=cpu
if [[ ! -f results/phase_2_15/value/data_train.npz ]]; then PYTHONPATH=src python scripts/v215/build_vdata215.py --roots $ROOTS --out results/phase_2_15/value --per-ds 120; fi
conda activate opman_gpu; export OPLAY_DEVICE=cuda
if [[ ! -d results/phase_2_15/value/v215 ]]; then PYTHONPATH=src python scripts/v210b/train_v210b.py --data results/phase_2_15/value --out results/phase_2_15/value/v215; fi
echo "models215 done $(date '+%H:%M')"
