#!/usr/bin/env bash
# SUPERSEDED 15:57 by scripts/v55b/sweep55b.sh (DECISIONS E20: count-based cut-off and the N = 20 000 face-share sweep); kept for the record.
# Phase 5.5b collection cut-off (DECISIONS E17, E18): at the cut-off (default 18:20; argument HHMM) stop the flip-seek / refine-seek collection units (unfinished trials have no json
# and are ignored by the loader), wait for the held-out sets, then train the data-composition grid: lane 0 builds the pooled caches and
# trains its cells; lanes 1 and 2 start once the caches exist (scripts/v55b/gridq55b.sh; finished cells are skipped). Resumable.
set -u; cd "$(dirname "$0")/../.."
L() { local n=$1; shift; if systemctl --user is-active --quiet bdex-$n.service; then echo "running  $n"; else bash scripts/guard/launch.sh $n "$@" && echo "launched $n"; fi; }
CUT=${1:-1820}
until [ $((10#$(date +%H%M))) -ge $CUT ]; do sleep 60; done
for u in $(systemctl --user list-units --all --plain --no-legend 'bdex-p55b_fs*' 'bdex-p55b_rs_*' | awk '{print $1}'); do systemctl --user stop "$u"; done
echo "$(date +%H:%M:%S) COLLECTION_STOPPED"
while systemctl --user list-units --plain --no-legend 'bdex-p55b_val_*' | grep -q running; do sleep 30; done
L p55b_gridq0 10G --env opman_gpu -- bash scripts/v55b/gridq55b.sh 0
until [ -f results/phase_5_5b/analysis/grid_pool.json ]; do sleep 30; done
L p55b_gridq1 6G --env opman_gpu -- bash scripts/v55b/gridq55b.sh 1
L p55b_gridq2 6G --env opman_gpu -- bash scripts/v55b/gridq55b.sh 2
echo "$(date +%H:%M:%S) CUTOFF_DONE"
