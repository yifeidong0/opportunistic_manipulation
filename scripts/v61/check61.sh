#!/usr/bin/env bash
# Phase 6.1 periodic check unit (systemd Restart=always).   bash scripts/v61/check61.sh start | stop
set -u; cd "$(dirname "$0")/../.."
case "${1:-start}" in
  start) systemd-run --user --quiet --unit=bdex-p61_check --slice=bdex.slice -p Restart=always -p RestartSec=30 -p MemoryMax=1G -p OOMScoreAdjust=200 \
           --working-directory="$PWD" -E PYTHONPATH=src -E OMP_NUM_THREADS=1 \
           bash -c "source \$HOME/miniconda3/etc/profile.d/conda.sh && conda activate opman && exec python scripts/v61/check61.py >> results/logs/p61_check.log 2>&1" ;;
  stop) systemctl --user stop bdex-p61_check.service ;;
esac
