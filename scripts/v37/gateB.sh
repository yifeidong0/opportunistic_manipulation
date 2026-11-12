#!/usr/bin/env bash
# Phase 3.7 Gate B chain (one GPU job): L2 ensembles (2 seeds), diffusion macro models (2 seeds), evaluation against no-motion and L1-unrolled W36-G.
#   scripts/guard/launch.sh p37_gateB 7G --env opman_gpu -- bash scripts/v37/gateB.sh
set -euo pipefail
export OPLAY_DEVICE=cuda OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OPLAY_THREADS=4 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
for s in 0 1; do [[ -f results/phase_3_7/models/mlp_s$s/config.json ]] || python scripts/v37/macro37.py train --family mlp --seed $s --epochs 60; done
for s in 0 1; do [[ -f results/phase_3_7/models/diff_s$s/config.json ]] || python scripts/v37/macro37.py train --family diff --seed $s --epochs 200; done
python scripts/v37/macro37.py eval --models mlp_s0,mlp_s1,diff_s0,diff_s1 --l1 results/phase_3_6/models/w36_G
echo GATEB_DONE
