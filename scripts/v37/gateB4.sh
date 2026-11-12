#!/usr/bin/env bash
# Gate B diagnosis: data-size curve for the body-frame macro MLP (roots U = 1/3, U+G = 2/3, all = 1): flat curve = information missing from the inputs.
set -euo pipefail
export OPLAY_DEVICE=cuda OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OPLAY_THREADS=4
[[ -f results/phase_3_7/models/mlp_s0_rU/config.json ]] || python scripts/v37/macro37.py train --family mlp --seed 0 --epochs 200 --frame body --roots U --tag rU
[[ -f results/phase_3_7/models/mlp_s0_rUG/config.json ]] || python scripts/v37/macro37.py train --family mlp --seed 0 --epochs 200 --frame body --roots U,G --tag rUG
python scripts/v37/macro37.py eval --models mlp_s0_rU,mlp_s0_rUG,mlp_s1_b --out gateB_curve.json
echo GATEB4_DONE
