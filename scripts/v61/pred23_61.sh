#!/usr/bin/env bash
# Phase 6.1 prediction-error comparison, v3 data vs v2 data (user request 2026-11-29 18:00): at 05:00 on 11-30, rebuild the shards, train the
# default model (outcome DiT + PointNet, train61, 80 000 steps max, best validation checkpoint) on ALL collection-v3 samples (PRED_v3full) and on
# the same number of v2 samples (PRED_v2full; per-cell closest match, scripts/v61/subset61.py full); meanwhile collect the OOD transition set
# (scripts/v61/oodset61.py, 2 roots per test cell, 3 units, collection 26 workers -- data collection keeps priority); then the offline prediction
# error on in-domain validation and OOD transitions (scripts/v61/evalood61.py; reference: W4_L1200_o_dit). Resumable.
#   bash scripts/guard/launch.sh p61_pred23 1G --env opman -- bash scripts/v61/pred23_61.sh
set -u; cd "$(dirname "$0")/../.."; MD=results/phase_6_1/models; log() { echo "$(date +%H:%M:%S) $*"; }
E=(env P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1)
until [ "$(date +%Y%m%d%H%M)" -ge 202611300500 ]; do sleep 300; done; log "start"
if [ ! -f results/phase_6_1/subsets/v3_full.json ]; then
  bash scripts/guard/launch.sh p61_shard_pred 10G --env opman --wait -- "${E[@]}" python scripts/v61/shard61.py
  python scripts/v61/subset61.py full; log "subsets built"
fi
systemctl --user is-active --quiet bdex-p61_oodset || bash scripts/guard/launch.sh p61_oodset 1G --env opman -- env PYTHONPATH=src python scripts/v61/oodset61.py --units 3 --roots-per-cell 2 --collect 26 --restore 29
for v in v3 v2; do
  [ -f "$MD/PRED_${v}full/model.pt" ] || systemctl --user is-active --quiet "bdex-p61_train_PRED_$v" || bash scripts/guard/launch.sh "p61_train_PRED_$v" 16G --env opman_gpu -- env OPLAY_DEVICE=cuda PYTHONPATH=src \
    python scripts/v61/train61.py --tag "PRED_${v}full" --subset "results/phase_6_1/subsets/${v}_full.json" --family o_dit --steps 80000 --val-every 2000
  sleep 300                                                                                       # stagger the two data loads (host memory)
done
until [ -f "$MD/PRED_v3full/model.pt" ] && [ -f "$MD/PRED_v2full/model.pt" ] && ! systemctl --user is-active --quiet bdex-p61_oodset; do sleep 120; done; log "models trained, OOD set collected"
bash scripts/guard/launch.sh p61_evalood 16G --env opman_gpu --wait -- "${E[@]}" OPLAY_DEVICE=cuda python scripts/v61/evalood61.py --models PRED_v2full,PRED_v3full,W4_L1200_o_dit
log "PRED23_DONE (results/phase_6_1/evalood/summary.md)"
