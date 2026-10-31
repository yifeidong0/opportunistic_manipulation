#!/usr/bin/env bash
# Phase 2.5: every 30 minutes re-aggregate logs, render panels / web clips (publishing is done by the assistant session).
cd "$(dirname "$0")/.."
while true; do
  OMP_NUM_THREADS=2 python -m opportunistic_play.reporting.aggregate25 >> results/logs/p25_refresh.log 2>&1
  OMP_NUM_THREADS=2 python -m opportunistic_play.reporting.aggregate26 >> results/logs/p25_refresh.log 2>&1
  OMP_NUM_THREADS=2 python -m opportunistic_play.reporting.aggregate27 >> results/logs/p25_refresh.log 2>&1
  python -m opportunistic_play.reporting.true
  echo "$(date +%H:%M) refreshed" >> results/logs/p25_refresh.log
  sleep 1800
done
