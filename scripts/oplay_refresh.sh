#!/usr/bin/env bash
# Every 30 minutes: re-aggregate logs, regenerate figures / media / tables for the page (publishing is done by the assistant session).
cd "$(dirname "$0")/.."
while true; do
  OMP_NUM_THREADS=2 python -m opportunistic_play.reporting.build_site >> results/logs/oplay_refresh.log 2>&1
  python -m opportunistic_play.reporting.results_md > docs/opportunistic_play/RESULTS_TABLES.md 2>/dev/null
  OMP_NUM_THREADS=2 python -m opportunistic_play.reporting.aggregate2 >> results/logs/oplay_refresh.log 2>&1
  echo "$(date +%H:%M) site data refreshed" >> results/logs/oplay_refresh.log
  sleep 1800
done
