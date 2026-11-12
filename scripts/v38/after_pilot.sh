#!/usr/bin/env bash
# Phase 3.8 post-pilot chain (idempotent): segments -> collector comparison -> L2 per arm (GPU, fast) -> L1-38 (GPU). Run inside the guard.
set -euo pipefail
cd "$(dirname "$0")/../.."
source "$HOME/miniconda3/etc/profile.d/conda.sh"; conda activate opman; export PYTHONPATH=src OMP_NUM_THREADS=1 OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json
python scripts/v38/seg38.py --roots results/phase_3_8/play/A results/phase_3_8/play/B results/phase_3_8/play/C results/phase_3_8/play/D results/phase_3_8/play/E --tag pilot
python scripts/v38/gr38.py --root results/phase_3_8/play --arms A B C D E --out results/phase_3_8/analysis/gr38_pilot.json
echo SEG_DONE
