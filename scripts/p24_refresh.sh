#!/usr/bin/env bash
# Phase 2.2: every 30 minutes re-aggregate logs, render panels / web clips (publishing is done by the assistant session).
cd "$(dirname "$0")/.."
while true; do
  OMP_NUM_THREADS=2 python -m opportunistic_play.reporting.aggregate24 >> results/logs/p24_refresh.log 2>&1
  python -m opportunistic_play.reporting.results22_md > docs/cross_effector_wm_2_2/RESULTS_TABLES.md 2>>results/logs/p24_refresh.log
  echo "$(date +%H:%M) refreshed" >> results/logs/p24_refresh.log
  sleep 1800
done
