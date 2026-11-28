#!/usr/bin/env bash
# Phase 3.11 steps 2/3 (user plan 23:16): averaging vs contact-mode-conditioned L2 on the pooled seed-0 play, historical init, 20 epochs; ranking
# auxiliary lambda 0 / 0.3 / 1.0; then the shared offline evaluation (results/phase_3_11/analysis/l2m_eval_s0.json). Every step skips existing outputs.
set -euo pipefail; cd "$(dirname "$0")/../.."
E="env OPLAY_DEVICE=cuda OPLAY_GPU_FRACTION=0.5 OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json"
$E python scripts/v311/train311_l2m.py train --tag pool_avg_s0h --kind avg --epochs 20
$E python scripts/v311/train311_l2m.py train --tag pool_mode_s0h --kind mode --lambda-rank 0 --epochs 20
$E python scripts/v311/train311_l2m.py train --tag pool_moder03_s0h --kind mode --lambda-rank 0.3 --epochs 20
$E python scripts/v311/train311_l2m.py train --tag pool_moder10_s0h --kind mode --lambda-rank 1.0 --epochs 20
$E python scripts/v311/train311_l2m.py eval --models pool_avg_s0h pool_mode_s0h pool_moder03_s0h pool_moder10_s0h G2_s0h U_s0h --out results/phase_3_11/analysis/l2m_eval_s0.json
echo "l2mchain done $(date +%H:%M)"
