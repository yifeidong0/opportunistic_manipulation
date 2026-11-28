#!/usr/bin/env bash
# Pilot of the training chain on the collection contexts completed so far (interface check only; outputs tagged 'pilot', never used for a claim)
set -euo pipefail; export PYTHONPATH=src OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OPLAY_DEVICE=cuda OPLAY_GPU_FRACTION=0.6
python scripts/v311/seg311.py --roots results/phase_3_11/play/s0/G2 --tag G2_pilot --out results/phase_3_11/segments_pilot
python scripts/v311/train311_l2.py train --seg results/phase_3_11/segments_pilot/seg311_G2_pilot.npz --tag G2_pilot --epochs 15 --seed 0 --M 3
python scripts/v311/train311_l2.py eval --seg results/phase_3_11/segments_pilot/seg311_G2_pilot.npz --models G2_pilot --out results/phase_3_11/analysis/l2eval_pilot.json
