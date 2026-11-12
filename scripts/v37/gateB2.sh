#!/usr/bin/env bash
# Phase 3.7 Gate B, second model generation (body-frame targets/inputs, more epochs, diffusion x0 clipping + alpha-bar floor 1e-3):
#   scripts/guard/launch.sh p37_gateB3 7G --env opman_gpu -- bash scripts/v37/gateB2.sh
set -euo pipefail
export OPLAY_DEVICE=cuda OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OPLAY_THREADS=4 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
for s in 0 1; do [[ -f results/phase_3_7/models/mlp_s${s}_b/config.json ]] || python scripts/v37/macro37.py train --family mlp --seed $s --epochs 200 --frame body --tag b; done
for s in 0 1; do [[ -f results/phase_3_7/models/diff_s${s}_b/config.json ]] || python scripts/v37/macro37.py train --family diff --seed $s --epochs 600 --frame body --tag b; done
python scripts/v37/macro37.py eval --models mlp_s0_b,mlp_s1_b,diff_s0_b,diff_s1_b --out gateB_v1.json
echo GATEB2_DONE
