#!/usr/bin/env bash
# GPU job from a Phase 2.10b source snapshot: scripts/v210b/gpu.sh <snap tag> <python args...>. One GPU job at a time.
source $HOME/miniconda3/etc/profile.d/conda.sh && conda activate opman_gpu
snap=$1; shift; export PYTHONPATH=results/oplay210b/snap/$snap/src OPLAY_DEVICE=cuda OPLAY_THREADS=4 OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OPLAY_GPU_FRACTION=${OPLAY_GPU_FRACTION:-0.5} PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
exec python "$@"
