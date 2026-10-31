#!/usr/bin/env bash
# GPU training wrapper for the Phase 2.8 model (training-only env with CUDA torch; checkpoints stay CPU-loadable)
source $HOME/miniconda3/etc/profile.d/conda.sh && conda activate opman_gpu
export PYTHONPATH=src OPLAY_DEVICE=cuda OPLAY_THREADS=4
exec python -m opportunistic_play.models.train28 "$@"
