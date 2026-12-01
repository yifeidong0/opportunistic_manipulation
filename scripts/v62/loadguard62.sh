#!/usr/bin/env bash
# Phase 6.2 workstation load guard (12-01 17:40): while a per-step training (l162.py train) holds > 8 GB host memory -- its data load, about
# 25 GB at the peak, before the data move to the GPU -- keep coverage collection paused (results/phase_6_2/cov/.pause); remove the pause once no
# such load is running. Replaces the fixed 10-min resume of perstep62.sh, which resumed coverage too early when a load took 15 min (17:37).
#   bash scripts/guard/launch.sh p62_loadguard 1G --env opman -- bash scripts/v62/loadguard62.sh
set -u; cd "$(dirname "$0")/../.."; P=results/phase_6_2/cov/.pause; held=0
while true; do
  big=$(ps -eo rss=,args= | awk '/l162.py train/ && !/awk/ && $1 > 8000000 {n++} END {print n+0}')
  if [ "$big" -gt 0 ]; then
    [ -f $P ] || echo "$(date '+%m-%d %H:%M:%S') per-step load running -> coverage paused"; touch $P; held=1
  elif [ "$held" = 1 ]; then
    rm -f $P; held=0; echo "$(date '+%m-%d %H:%M:%S') load finished -> coverage resumed"
  fi
  sleep 10
done
