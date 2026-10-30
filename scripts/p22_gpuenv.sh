#!/usr/bin/env bash
# Training-only conda env with a CUDA torch build (the main env's torch is CPU-only). Prebuilt wheels, no compilation.
set -e
source $HOME/miniconda3/etc/profile.d/conda.sh
conda create -y -n opman_gpu python=3.11
conda activate opman_gpu
pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cu124
pip install --no-cache-dir numpy scipy trimesh pyyaml
python -c "import torch;print('torch',torch.__version__,'cuda',torch.cuda.is_available())"
