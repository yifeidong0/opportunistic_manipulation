#!/usr/bin/env bash
# Phase 6.2 coverage-driven play orchestrator unit (copy of scripts/v61/orch61.sh for scripts/v62/collect62.py; systemd Restart=always:
# the orchestrator rebuilds its state from disk after any crash). Resume after a reboot / power loss = the same start command.
#   P62_ROOT_BASE=70000 P62_MAX_LAYER=500 bash scripts/v62/orch62.sh start | stop | status     (workstation: P62_ROOT_BASE=90000)
set -u; cd "$(dirname "$0")/../.."
case "${1:-start}" in
  start) OOMP=(); [ "$(systemctl --version | awk 'NR==1{print $2}')" -ge 248 ] && OOMP=(-p ManagedOOMPreference=avoid)
         O=${P62_ORCH:-p62c_orch}   # goal-free play: P62_ORCH=p62g_orch P62_DIR=results/phase_6_2/gf P62_UNIT=p62g_w_ P62_JOB=scripts/v62/q62gf.sh
         mkdir -p ${P62_DIR:-results/phase_6_2/cov} results/logs
         systemd-run --user --quiet --unit=bdex-$O --slice=bdex.slice -p Restart=always -p RestartSec=20 -p MemoryMax=2G -p OOMScoreAdjust=200 "${OOMP[@]}" \
           --working-directory="$PWD" -E PYTHONPATH=src -E OMP_NUM_THREADS=1 -E P62_ROOT_BASE=${P62_ROOT_BASE:-70000} -E P62_MAX_LAYER=${P62_MAX_LAYER:-500} \
           -E P62_SYSTEMS=${P62_SYSTEMS:-} -E P62_CELLS=${P62_CELLS:-} -E P62_PEER_STATE=${P62_PEER_STATE:-} -E P62_BUDGET=${P62_BUDGET:-} -E P62_DIR=${P62_DIR:-results/phase_6_2/cov} -E P62_UNIT=${P62_UNIT:-p62c_w_} -E P62_JOB=${P62_JOB:-scripts/v62/q62.sh} \
           bash -c "source \$HOME/miniconda3/etc/profile.d/conda.sh && conda activate opman && exec python scripts/v62/collect62.py >> results/logs/$O.log 2>&1" ;;
  stop) systemctl --user stop bdex-${P62_ORCH:-p62c_orch}.service ;;
  status) systemctl --user status bdex-p62c_orch.service --no-pager | head -5; head -c 600 results/phase_6_2/cov/state.json; echo ;;
esac
