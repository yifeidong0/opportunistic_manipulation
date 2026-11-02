#!/usr/bin/env bash
# Retrain the world model (settings of a0) and outcome model (settings of p1) on the 21 retained training objects of split v3, then the fixed prediction test. Run from the frozen worktree.
export OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json
what=$1
if [ "$what" = wm ]; then
  mkdir -p results/oplay28c/wm/eval; bash scripts/p28_train_gpu.sh --roots results/oplay28c/play/a --out results/oplay28c/wm/a --steps 8000 || exit 1
  bash scripts/v2/gpu.sh scripts/v2/wm_eval.py --ckpt results/oplay28c/wm/a --roots results/oplay28c/play/a --out results/oplay28c/wm/eval/a_train.json
  exec bash scripts/v2/gpu.sh scripts/v2/wm_eval.py --ckpt results/oplay28c/wm/a --roots results/oplay28b/play/x --held-out --out results/oplay28c/wm/eval/a_exposed.json
else
  exec bash scripts/v2/gpu.sh scripts/v2/pom_v2.py p results/oplay28c/practice/r1
fi
