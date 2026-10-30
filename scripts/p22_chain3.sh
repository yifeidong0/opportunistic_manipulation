#!/usr/bin/env bash
# Phase 2.2 chain 3: GPU model g1wide ready -> eval C (final-protocol planner v3 cells, in-domain / OOD / long horizon)
cd "$(dirname "$0")/.."
while [ ! -f results/oplay22/wm/g1wide/metrics.json ]; do sleep 20; done
echo "$(date +%H:%M) g1wide ready -> eval C"
scripts/guard/launch.sh p22_queue_ec 1G -- python scripts/guard/queue.py jobs/p22_eval_c.txt --parallel 4 --global-prefix p22_ec --min-free-gb 5
