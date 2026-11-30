#!/usr/bin/env bash
# Phase 6.1 orchestrator unit (systemd Restart=always): restarts the orchestrator after any crash; the orchestrator rebuilds its state from disk.
#   bash scripts/v61/orch61.sh start | stop | status      (second machine: P61_ROOT_BASE=50000 P61_MAX_LAYER=1000 bash scripts/v61/orch61.sh start)
set -u; cd "$(dirname "$0")/../.."
case "${1:-start}" in
  start) OOMP=(); [ "$(systemctl --version | awk 'NR==1{print $2}')" -ge 248 ] && OOMP=(-p ManagedOOMPreference=avoid)   # property needs systemd >= 248 (workstation: 245)
         systemd-run --user --quiet --unit=bdex-p61_orch --slice=bdex.slice -p Restart=always -p RestartSec=20 -p MemoryMax=2G -p OOMScoreAdjust=200 "${OOMP[@]}" \
           --working-directory="$PWD" -E PYTHONPATH=src -E OMP_NUM_THREADS=1 -E P61_ROOT_BASE=${P61_ROOT_BASE:-10000} -E P61_MAX_LAYER=${P61_MAX_LAYER:-2000} -E P61_SYSTEMS=${P61_SYSTEMS:-} \
           bash -c "source \$HOME/miniconda3/etc/profile.d/conda.sh && conda activate opman && exec python scripts/v61/collect61.py >> results/logs/p61_orch.log 2>&1" ;;
  stop) systemctl --user stop bdex-p61_orch.service ;;
  status) systemctl --user status bdex-p61_orch.service --no-pager | head -5; cat results/phase_6_1/state.json | head -20 ;;
esac
