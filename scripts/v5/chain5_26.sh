#!/usr/bin/env bash
# Phase 5 5.26 (container): one nested data increment with the unchanged collection distribution — two more play5 H collections of the 5.12 r1
# kind (arm M, all families, 4 decisions per scene, up to 32 scenes, 12,000 ticks each, fresh seeds) run in parallel on the CPU, then both
# architectures retrained from scratch on the enlarged root set (6k steps, seed 0; GPU) and scored on the SAME frozen dev / confirm sets as
# 5.20–5.28. Outputs results/phase_5/5.26/H/{r2,r3} (data), results/phase_5/5.26/H/{ens,dit_x0}_s0 (models), gate records tagged *_26. Resumable.
#   scripts/guard/launch.sh g5_chain26 14G --env opman_gpu -- bash scripts/v5/chain5_26.sh
set -u; cd "$(dirname "$0")/../.."; STEPS=${STEPS:-6000}
collect() { local out=$1 seed=$2; if [ -f "$out/index.json" ] && grep -q '"status": "COMPLETE"' "$out/index.json"; then echo "[chain26] skip $out"; return; fi
  bash -c "source \$HOME/miniconda3/etc/profile.d/conda.sh && conda activate opman && env P39_CTX=p5_H_$(basename $out) P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1 python scripts/v5/play5.py --track H --out $out --ticks 12000 --decisions 4 --k 8 --max-scenes 32 --seed $seed"; }
# the simulator lives in env opman; the chain itself runs in opman_gpu (torch + CUDA) for training and gating
echo "[chain26] $(date '+%H:%M:%S') collect r2 / r3"; collect results/phase_5/5.26/H/r2 5126 & collect results/phase_5/5.26/H/r3 5127 & wait
for r in r2 r3; do grep -q '"status": "COMPLETE"' results/phase_5/5.26/H/$r/index.json 2>/dev/null || { echo "[chain26] collection $r incomplete: stopping before training"; exit 1; }; done
roots="results/phase_5/5.12/H results/phase_5/5.01/H results/phase_5/5.26/H"
train() { local m=$1 out=$2; local extra=""; [ "$m" = dit ] && extra="--pred x0"; if [ -f "$out/metrics.json" ]; then echo "[chain26] skip $out"; return; fi; echo "[chain26] $(date '+%H:%M:%S') train $m -> $out"; env OPLAY_DEVICE=cuda PYTHONPATH=src python scripts/v5/train5.py --model $m --roots $roots --out "$out" --steps $STEPS --batch 128 --val-every 1000 --ckpt-every 250 --seed 0 $extra && rm -f "$out/ckpt.pt"; }
train ens results/phase_5/5.26/H/ens_s0; train dit results/phase_5/5.26/H/dit_x0_s0
for set in dev confirm; do
  extra=""; [ "$set" = confirm ] && extra="--confirm-roots results/phase_5/5.20/H/confirm_r0"
  echo "[chain26] $(date '+%H:%M:%S') gate5 H $set"; env OPLAY_DEVICE=cuda PYTHONPATH=src python scripts/v5/gate5.py --track H --roots $roots --set $set $extra --models dit:results/phase_5/5.26/H/dit_x0_s0 ens:results/phase_5/5.26/H/ens_s0
  PYTHONPATH=src python scripts/v5/gate5.py --track H --set $set --roots $roots --table >/dev/null
done
touch results/phase_5/5.26/.chain_done; echo "[chain26] $(date '+%H:%M:%S') done"
