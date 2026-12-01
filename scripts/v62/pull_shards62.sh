#!/usr/bin/env bash
# Copy the workstation's outcome shards of the common training set (results/phase_6_1/shards there, 1 206 cells, rebuilt 12:56 with the
# laptop v3 records) to results/phase_6_2/shards_ws on the laptop (never over the laptop's own Phase 6.1 shards), for laptop-GPU training
# of lower-priority models (user 12-01 13:30). Resumable; lowest priority.
#   bash scripts/guard/launch.sh p62_pull_shards 1G --env opman -- nice -n 19 ionice -c 3 bash scripts/v62/pull_shards62.sh
set -u; cd "$(dirname "$0")/../.."; mkdir -p results/phase_6_2/shards_ws
echo "$(date '+%F %T') pull_shards62: start"
rsync -a --info=stats1 yif-aloe:Documents/git/opportunistic_manipulation/results/phase_6_1/shards/ results/phase_6_2/shards_ws/ || { echo FAILED; exit 1; }
echo "$(date '+%F %T') pull_shards62: PULL_DONE"
