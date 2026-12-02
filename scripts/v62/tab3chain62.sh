#!/usr/bin/env bash
# Phase 6.2 Table III data chain on the laptop (E55): wait for the workstation coverage copy and the drained laptop coverage, then
# tab3_62 subsets -> links -> shards (cov, ours) -> filter, then copy shards / subsets / summary to the workstation (same paths, no deletion).
# Every stage is resumable (per-cell subset files, shard61 signatures, idempotent links / filter). Parallel parts inside this one unit.
#   bash scripts/guard/launch.sh p62L_tab3 12G --env opman -- bash scripts/v62/tab3chain62.sh 8
set -u; cd "$(dirname "$0")/../.."; P=${1:-8}; WS=yif-aloe:Documents/git/opportunistic_manipulation
E=(env P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1)
log() { echo "$(date '+%m-%d %H:%M:%S') $*"; }
while systemctl --user is-active -q bdex-p62L_pullcov; do sleep 30; done
log "top-up of the workstation coverage copy"; nice -n 10 rsync -a "$WS/results/phase_6_2/cov/data/" results/phase_6_2/cov_ws/data/ || { log "rsync failed"; exit 1; }
while [ "$(systemctl --user list-units --plain --no-legend 'bdex-p62c_w_*' | wc -l)" -gt 0 ]; do sleep 30; done
log "subsets ($P parts)"; for k in $(seq 0 $((P - 1))); do "${E[@]}" python scripts/v62/tab3_62.py subsets --part "$k" --parts "$P" & done; wait
n=$(ls results/phase_6_2/tab3/subsets/*.json 2>/dev/null | wc -l); log "subset files $n"; [ "$n" -ge 1206 ] || { log "subsets incomplete"; exit 1; }
log "links"; "${E[@]}" python scripts/v62/tab3_62.py links || exit 1
for s in cov ours; do log "shards $s"; for k in $(seq 0 $((P - 1))); do "${E[@]}" python scripts/v62/tab3_62.py shards --scheme "$s" --part "$k" --parts "$P" & done; wait; done
log "filter"; "${E[@]}" python scripts/v62/tab3_62.py filter || exit 1
log "copy to the workstation"; ssh yif-aloe 'mkdir -p ~/Documents/git/opportunistic_manipulation/results/phase_6_2/tab3'
nice -n 10 rsync -a results/phase_6_2/tab3/shards results/phase_6_2/tab3/subsets results/phase_6_2/tab3/summary.json "$WS/results/phase_6_2/tab3/" || { log "copy failed"; exit 1; }
log TAB3_CHAIN_DONE
