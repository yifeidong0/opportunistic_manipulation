#!/usr/bin/env bash
# H1 matched retraining: macro MLP on U+GR vs U+DG (same architecture / epochs / seeds); evaluated on the common held-out rows incl. per-arm strata.
set -euo pipefail
export OPLAY_DEVICE=cuda OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OPLAY_THREADS=4
for s in 0 1; do
  [[ -f results/phase_3_7/models/mlp_s${s}_UGR/config.json ]] || python scripts/v37/macro37.py train --family mlp --seed $s --epochs 200 --frame body --roots U,GR --tag UGR
  [[ -f results/phase_3_7/models/mlp_s${s}_UDG/config.json ]] || python scripts/v37/macro37.py train --family mlp --seed $s --epochs 200 --frame body --roots U,DG --tag UDG
done
python scripts/v37/macro37.py eval --models mlp_s0_UGR,mlp_s1_UGR,mlp_s0_UDG,mlp_s1_UDG --out gateB_dg.json
echo GATEB5_DONE
