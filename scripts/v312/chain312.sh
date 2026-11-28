#!/usr/bin/env bash
# Phase 3.12 GPU chain (ONE guarded unit, env opman_gpu; resumable: a model with "finished": true in train_state.json is skipped, an
# interrupted one resumes from its ckpt.pt). Order: primary multi-mask DiT, then the matched ablations (PLAN_312 §6D / §7.2):
# deterministic Transformer, future-mask-only DiT, no-history DiT, 30 % and 10 % data fractions. Identical recipe for all.
#   scripts/guard/launch.sh g312_chain 16G --env opman_gpu -- bash scripts/v312/chain312.sh
set -u
export PYTHONPATH=src OPLAY_DEVICE=cuda OPLAY_GPU_FRACTION=0.6 OMP_NUM_THREADS=4
STEPS=${STEPS:-40000}
run() {  # name, extra args
  local name=$1; shift; local M=results/phase_3_12/models/$name
  if grep -q '"finished": true' $M/train_state.json 2>/dev/null; then echo "$(date +%H:%M:%S) $name done, skip"; return; fi
  echo "$(date +%H:%M:%S) train $name $*"; python scripts/v312/train312.py --out $M --steps $STEPS "$@" || { echo "$(date +%H:%M:%S) train $name FAILED (chain stops)"; exit 1; }
  echo "$(date +%H:%M:%S) trained $name"
}
run dit_s0
run det_s0 --det
run dit_fo_s0 --masks 1,0,0
run dit_nohist_s0 --nohist
run dit_f30_s0 --frac 0.3
run dit_f10_s0 --frac 0.1
echo "$(date +%H:%M:%S) chain done"
