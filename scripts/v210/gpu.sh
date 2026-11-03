#!/usr/bin/env bash
# GPU training from a source snapshot: scripts/v210/gpu.sh <snap tag> <python args...>. One training on the GPU at a time (simulator start-up needs GPU memory).
source $HOME/miniconda3/etc/profile.d/conda.sh && conda activate opman_gpu
snap=$1; shift; export PYTHONPATH=results/oplay210/snap/$snap/src OPLAY_DEVICE=cuda OPLAY_THREADS=4 OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OPLAY_GPU_FRACTION=${OPLAY_GPU_FRACTION:-0.4} PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
exec python "$@"
