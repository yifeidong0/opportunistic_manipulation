#!/usr/bin/env bash
# Phase 6.2 workstation GPU lane B (outcome models next to the per-step chain; FORECAST_62 section 4, DECISIONS E33):
# O62m_s1 (40k) -> main OMO-WM E1.1 s0 (all v3 + v2; after the W1 shard rerun) -> O62m_s2 (40k) -> O62_s1 -> O62_s2. Resumable: finished models (model.pt) are skipped,
# an interrupted training resumes from its train_ckpt.pt. Relaunch: bash scripts/guard/launch.sh p62_laneb 40G --env opman_gpu -- bash scripts/v62/laneb62.sh
set -u; cd "$(dirname "$0")/../.."; log() { echo "$(date '+%m-%d %H:%M:%S') $*"; }
E=(env P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1 OPLAY_DEVICE=cuda)
while systemctl --user is-active -q bdex-p62_O62m_s0; do sleep 60; done
run() { local t=$1; shift; [ -f "results/phase_6_2/models/$t/model.pt" ] && { log "skip $t (done)"; return 0; }
  log "train $t $*"; "${E[@]}" python scripts/v62/train62.py --tag "$t" "$@" && [ -f "results/phase_6_2/models/$t/model.pt" ] && log "done $t" || { log "FAILED $t"; exit 1; }; }
run O62m_s1 --seed 1 --steps 40000 --step-subset 2500 --plain
while systemctl --user list-units 'bdex-p62_shard_*' --no-legend | grep -q running; do log "E1.1 s0 waits for the W1 shard rerun"; sleep 300; done
n=$(grep -l SHARD61_DONE results/logs/p62_shard_{0..17}.log 2>/dev/null | wc -l); [ "$n" -ge 18 ] || { log "only $n of 18 shard parts finished: stop"; exit 1; }
run O62_s0 --seed 0 --steps 80000
run O62m_s2 --seed 2 --steps 40000 --step-subset 2500 --plain
run O62_s1 --seed 1 --steps 80000                                                     # main OMO-WM seeds 1-2 after the per-step chain (they do not fit next to a per-step model)
run O62_s2 --seed 2 --steps 80000
log "LANEB62_DONE"
