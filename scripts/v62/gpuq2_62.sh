#!/usr/bin/env bash
# Phase 6.2 workstation GPU main queue v2 (user 12-02 20:15: Table II at most 3 seeds -> no seed 3 / 4 work; GPU jobs queued in advance).
# Table III L100 (E68): finish F62t3_ours_L100_s2, then offline metrics of the L100 seeds 1-2. The per-step flow-matching seeds run in their
# own polling queue (scripts/v62/l1fmq62.sh) so they start the minute GPU / host memory allows, in parallel with this queue. Resumable.
#   bash scripts/guard/launch.sh p62_gpuq2 1G --env opman -- bash scripts/v62/gpuq2_62.sh
set -u; cd "$(dirname "$0")/../.."; log() { echo "$(date '+%m-%d %H:%M:%S') $*"; }
E=(env P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1 OPLAY_DEVICE=cuda)
done_m() { [ -f "results/phase_6_2/models/$1/model.pt" ]; }
g() { local t=$1; shift; done_m "$t" && return 0
  if systemctl --user is-active -q "bdex-p62_$t"; then log "wait $t"; while systemctl --user is-active -q "bdex-p62_$t"; do sleep 60; done
  else log "train $t"; bash scripts/guard/launch.sh "p62_$t" 40G --env opman_gpu --wait -- "${E[@]}" "$@"; fi; done_m "$t" || { log "FAILED $t"; exit 1; }; }
for s in 1 2; do for sc in cov ours; do g F62t3_${sc}_L100_s$s python scripts/v62/fm62.py --tag F62t3_${sc}_L100_s$s --seed $s --steps 40000 --plain --shards results/phase_6_2/tab3/shards/${sc}_L100 --versions all; done; done
M100=F62t3_cov_L100_s1,F62t3_ours_L100_s1,F62t3_cov_L100_s2,F62t3_ours_L100_s2
[ -f results/phase_6_2/evalood_tab3/F62t3_ours_L100_s2.json ] || bash scripts/guard/launch.sh p62_evalood_t3l100 16G --env opman_gpu --wait -- env EVALOOD_OUT=results/phase_6_2/evalood_tab3 EVALOOD_MODELS=results/phase_6_2/models "${E[@]}" python scripts/v61/evalood61.py --models $M100
[ -f results/phase_6_2/rank_tab3_l100/F62t3_ours_L100_s2.json ] || bash scripts/guard/launch.sh p62_rank_t3l100 16G --env opman_gpu --wait -- "${E[@]}" python scripts/v62/rank62.py --models $M100 --out results/phase_6_2/rank_tab3_l100
log "GPUQ2_DONE"
