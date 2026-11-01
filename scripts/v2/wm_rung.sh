#!/usr/bin/env bash
# One rung of the world-model ladder: scripts/v2/wm_rung.sh <name> <train28 flags...>. Trains on all play passes listed in V2_ROOTS, then runs the fixed prediction test on held-out windows of training objects and on the exposed objects. Resumes from its checkpoint.
n=$1; shift; export OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V2.json; R=${V2_ROOTS:-results/oplay28b/play/a}; O=results/oplay28b/wm/$n; mkdir -p results/oplay28b/wm/eval
bash scripts/p28_train_gpu.sh --roots $R --out $O "$@" || exit 1
bash scripts/v2/gpu.sh scripts/v2/wm_eval.py --ckpt $O --roots $R --out results/oplay28b/wm/eval/${n}_train.json
exec bash scripts/v2/gpu.sh scripts/v2/wm_eval.py --ckpt $O --roots results/oplay28b/play/x --held-out --out results/oplay28b/wm/eval/${n}_exposed.json
