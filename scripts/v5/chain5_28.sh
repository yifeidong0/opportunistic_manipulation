#!/usr/bin/env bash
# Phase 5 5.28 repeatability: additional training seeds for both architectures on both tracks at the registered budget $STEPS (default 3000),
# identical roots / sets as 5.20; outputs results/phase_5/5.28/<T>/{ens,dit_x0}_s<seed>; gate5 on dev + confirm; tables. Resumable.
#   STEPS=3000 SEEDS="1 2" scripts/guard/launch.sh g5_chain28 14G --env opman_gpu -- bash scripts/v5/chain5_28.sh
set -u; cd "$(dirname "$0")/../.."; STEPS=${STEPS:-3000}; SEEDS=${SEEDS:-"1 2"}
train() { local m=$1 T=$2 seed=$3 out=$4; shift 4; local extra=""; [ "$m" = dit ] && extra="--pred x0"; if [ -f "$out/metrics.json" ]; then echo "[chain5] skip $out"; return; fi; echo "[chain5] $(date '+%H:%M:%S') train $m $T seed $seed -> $out"; env OPLAY_DEVICE=cuda PYTHONPATH=src python scripts/v5/train5.py --model $m --roots "$@" --out "$out" --steps $STEPS --batch 128 --val-every 1000 --ckpt-every 250 --seed $seed $extra && rm -f "$out/ckpt.pt"; }
for T in B H; do
  roots="results/phase_5/5.12/$T results/phase_5/5.01/$T"; [ "$T" = B ] && roots="$roots results/phase_5/5.06/B results/phase_5/5.07/B"; models=""
  for seed in $SEEDS; do train ens $T $seed results/phase_5/5.28/$T/ens_s$seed $roots; train dit $T $seed results/phase_5/5.28/$T/dit_x0_s$seed $roots; models="$models dit:results/phase_5/5.28/$T/dit_x0_s$seed ens:results/phase_5/5.28/$T/ens_s$seed"; done
  for set in dev confirm; do
    extra=""; [ "$set" = confirm ] && extra="--confirm-roots results/phase_5/5.20/$T/confirm_r0"
    echo "[chain5] $(date '+%H:%M:%S') gate5 $T $set seeds"; env OPLAY_DEVICE=cuda PYTHONPATH=src python scripts/v5/gate5.py --track $T --roots $roots --set $set $extra --models $models
    PYTHONPATH=src python scripts/v5/gate5.py --track $T --set $set --roots $roots --table >/dev/null
  done
done
touch results/phase_5/5.28/.chain_done; echo "[chain5] $(date '+%H:%M:%S') done"
