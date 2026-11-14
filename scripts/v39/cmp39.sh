#!/usr/bin/env bash
# Paired comparison on FULL39 sets: scripts/v39/cmp39.sh <set: dev39|locked39> <ctrl A> <ctrl B> [json]
cd "$(dirname "$0")/../.."; source "$HOME/miniconda3/etc/profile.d/conda.sh"; conda activate opman
export PYTHONPATH=src OMP_NUM_THREADS=1 OPLAY_MANIFEST=docs/cross_effector_wm_3_9/MANIFEST_39_full.json OPLAY_EVAL_ROOT=results/phase_3_9/eval
python scripts/v38/cmp38.py --set "$1" --a "$2" --b "$3" ${4:+--json "$4"} 2>&1 | grep -v -i "warn\|overwriting"
