#!/usr/bin/env bash
# Phase 3.7 Gate B, bounded corrective round (v2): body-frame models that also see the first 8 planned tick commands of the primitive (plan8).
#   scripts/guard/launch.sh p37_gateB5 7G --env opman_gpu -- bash scripts/v37/gateB3.sh
set -euo pipefail
export OPLAY_DEVICE=cuda OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OPLAY_THREADS=4 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
for s in 0 1; do [[ -f results/phase_3_7/models/mlp_s${s}_p8/config.json ]] || python scripts/v37/macro37.py train --family mlp --seed $s --epochs 200 --frame body --plan8 --tag p8; done
[[ -f results/phase_3_7/models/diff_s0_p8/config.json ]] || python scripts/v37/macro37.py train --family diff --seed 0 --epochs 600 --frame body --plan8 --tag p8
python scripts/v37/macro37.py eval --models mlp_s0_p8,mlp_s1_p8,diff_s0_p8 --out gateB_v2.json
echo GATEB3_DONE
