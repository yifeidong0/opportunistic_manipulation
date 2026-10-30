#!/usr/bin/env bash
# GPU training wrapper: training-only env (CUDA torch), checkpoints CPU-loadable. Usage: p22_train_gpu.sh <train-wm args...>
source $HOME/miniconda3/etc/profile.d/conda.sh && conda activate opman_gpu
export PYTHONPATH=src OPLAY_DEVICE=cuda OPLAY_THREADS=4
exec python -m opportunistic_play.cli train-wm "$@"
