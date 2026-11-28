#!/usr/bin/env bash
# chain5_21 = chain5 at 6,000 steps from scratch (5.21 second pulse), outputs under results/phase_5/5.21/<T>/{ens_s0_6k,dit_x0_s0_6k}; gate5 records tagged by the model dir name.
# Phase 5 5.20 first practical-budget comparison (PLAN_5 §7 D), one guarded GPU unit, resumable (finished models skipped):
# waits for the 5.12 r1 collections and the tiny-set fits, then per track (B, H): fresh ensemble and prediction-only DiT trained from scratch on
# identical roots (5.12 r0 + r1, 5.01 r0 [+ 5.06 / 5.07 for B]), 3,000 steps, batch 128, seed 0; then gate5 on the frozen dev set (val lineages)
# and the confirmation collection (results/phase_5/5.20/<T>/confirm_r0) with the no-motion and historical-ensemble references; tables to
# results/phase_5/analysis/table5_<T>_{dev,confirm}.md. The trainer honours the thermal pause file.
#   scripts/guard/launch.sh g5_chain 14G --env opman_gpu -- bash scripts/v5/chain5.sh
set -u; cd "$(dirname "$0")/../.."; STEPS=${STEPS:-6000}
true
train() { local m=$1 T=$2 out=$3; shift 3; local extra=""; [ "$m" = dit ] && extra="--pred x0"; if [ -f "$out/metrics.json" ]; then echo "[chain5] skip $out"; return; fi; echo "[chain5] $(date '+%H:%M:%S') train $m $T -> $out $extra"; env OPLAY_DEVICE=cuda PYTHONPATH=src python scripts/v5/train5.py --model $m --roots "$@" --out "$out" --steps $STEPS --batch 128 --val-every 500 --ckpt-every 250 $extra && rm -f "$out/ckpt.pt"; }   # DiT = x0 prediction (5.23: eps did not fit the tiny set, x0 did)
for T in B H; do
  roots="results/phase_5/5.12/$T results/phase_5/5.01/$T"; [ "$T" = B ] && roots="$roots results/phase_5/5.06/B results/phase_5/5.07/B"
  train ens $T results/phase_5/5.21/$T/ens_s0_6k $roots; train dit $T results/phase_5/5.21/$T/dit_x0_s0_6k $roots
  for set in dev confirm; do
    extra=""; [ "$set" = confirm ] && extra="--confirm-roots results/phase_5/5.20/$T/confirm_r0"
    echo "[chain5] $(date '+%H:%M:%S') gate5 $T $set"; env OPLAY_DEVICE=cuda PYTHONPATH=src python scripts/v5/gate5.py --track $T --roots $roots --set $set $extra --models dit:results/phase_5/5.21/$T/dit_x0_s0_6k ens:results/phase_5/5.21/$T/ens_s0_6k --baselines
    PYTHONPATH=src python scripts/v5/gate5.py --track $T --set $set --roots $roots --table
  done
done
touch results/phase_5/5.21/.chain_done; echo "[chain5] $(date '+%H:%M:%S') done"
