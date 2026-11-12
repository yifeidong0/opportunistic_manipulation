#!/usr/bin/env bash
# Phase 3.8 post-full-round chain (idempotent): segments (tag full) -> collector comparison -> GPU: L2 (Huber, balanced, 400 ep, 2 seeds; per-arm matched; id control) -> L1-38 full -> L1 imagination comparator.
set -euo pipefail; cd "$(dirname "$0")/../.."; source "$HOME/miniconda3/etc/profile.d/conda.sh"; conda activate opman; export PYTHONPATH=src OMP_NUM_THREADS=1 OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json
[ -f results/phase_3_8/segments/seg38_full.npz ] || python scripts/v38/seg38.py --roots results/phase_3_8/play/A results/phase_3_8/play/B results/phase_3_8/play/C results/phase_3_8/play/D results/phase_3_8/play/E --tag full
python scripts/v38/gr38.py --root results/phase_3_8/play --arms A B C D E --out results/phase_3_8/analysis/gr38_full.json
echo SEG_FULL_DONE
