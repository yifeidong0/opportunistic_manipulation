#!/usr/bin/env bash
# Run a Python module or script in the training environment on the GPU: scripts/v2/gpu.sh <python args...>
source $HOME/miniconda3/etc/profile.d/conda.sh && conda activate opman_gpu
export PYTHONPATH=src OPLAY_DEVICE=cuda OPLAY_THREADS=4
exec python "$@"
