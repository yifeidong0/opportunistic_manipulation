#!/usr/bin/env bash
# Phase 6.1 workstation model check at a layer milestone m (user request 2026-11-28 22:20): wait for results/phase_6_1/snapshots/L<m>.json,
# rebuild shards, train the default model on exactly m transitions per cell (tag W61_L<m>), run the check61 test route with it
# (scripts/v61/wscheck61.py). The privileged-simulator ceiling is not rerun: W61_SIM uses the same trials and deterministic scene variants.
# Every step skips finished work, so rerunning resumes.
#   bash scripts/guard/launch.sh p61_wsc_L<m> 1G --env opman -- bash scripts/v61/wscheck61_L.sh <m>
set -eu; cd "$(dirname "$0")/../.."; m="$1"; tag="W61_L$m"
E=(env P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1)
log() { echo "$(date +%H:%M:%S) $*"; }
until [ -f "results/phase_6_1/snapshots/L$m.json" ]; do sleep 300; done; log "snapshot L$m present"
if [ ! -f "results/phase_6_1/models/$tag/model.pt" ]; then
  bash scripts/guard/launch.sh "p61_shard_$tag" 10G --env opman --wait -- "${E[@]}" python scripts/v61/shard61.py; log "shards done"
  until [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader)" -lt 80 ]; do sleep 60; done
  bash scripts/guard/launch.sh "p61_train_$tag" 12G --env opman_gpu --wait -- env OPLAY_DEVICE=cuda PYTHONPATH=src python scripts/v61/train61.py --tag "$tag" --milestone "$m"; log "training done"
fi
[ -f "results/phase_6_1/models/$tag/model.pt" ] || { log "no model for $tag"; exit 1; }
bash scripts/guard/launch.sh "p61_wsc_wm_$tag" 1G --env opman --wait -- env PYTHONPATH=src python scripts/v61/wscheck61.py --method wm --tag "$tag" --model "results/phase_6_1/models/$tag" --units 8 --collect 21 --restore 29
log "CHECK_DONE $tag"
