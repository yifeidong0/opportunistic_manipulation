#!/usr/bin/env bash
# Phase 5.7 (DECISIONS H5, H6): restart the Phase 5.5 comparison runs on Conf56 / Conf56b only after the minimal-recipe training queue and the
# 144-trial render have finished, no Dev55 unit runs, and the slice's anonymous memory is < 8 GB; shared unit cap 12; drivers 60 s apart.
set -u; cd "$(dirname "$0")/../.."
F=/sys/fs/cgroup/user.slice/user-1000.slice/user@1000.service/bdex.slice
until grep -q TRAINQ57_DONE results/logs/p57_trainq.log 2>/dev/null && grep -q VID144_DONE results/logs/p56_vid144_final.log 2>/dev/null && [ $(systemctl --user list-units --plain --no-legend 'bdex-p57_d_*' | grep -c running) -eq 0 ] && [ $(awk '/^anon /{print int($2/1e9)}' $F/memory.stat) -lt 8 ]; do sleep 30; done
bash scripts/guard/launch.sh p56_confq6 1G --env opman -- env MAXU=12 bash scripts/v56/confq56.sh; sleep 60
bash scripts/guard/launch.sh p56_confqb5 1G --env opman -- env MAXU=12 bash scripts/v56/confq56b.sh
echo "$(date +%H:%M:%S) DEFERCONF57_DONE"
