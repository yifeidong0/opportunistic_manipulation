#!/usr/bin/env bash
# Phase 5.6 one-command resume (after a power loss, an OOM kill or a dead unit). Rebuilds pending work from validated outputs on disk:
#   1. integrity check (moves zero-length / unfinished trials to _crash_quarantine_<stamp>/; set --since ~30 min before the crash):
#      bash scripts/guard/launch.sh p56_crashcheck 3G --env opman --wait -- python scripts/v55b/crashcheck55b.py --apply --since "YYYY-MM-DD HH:MM" $(ls -d results/phase_5_6/eval/*/*/* results/phase_5_6/data/*/*/* 2>/dev/null)
#   2. bash scripts/v56/resume56.sh
# Every driver below is stateless (it re-iterates its job list, skips running units, and every worker skips finished trials / models), so it is
# restarted unless its log shows completion; units that died are relaunched by the restarted driver. Stages are listed in launch order.
set -u; cd "$(dirname "$0")/../.."
L() { local n=$1; shift; if systemctl --user is-active --quiet bdex-$n.service; then systemctl --user stop bdex-$n.service; fi; bash scripts/guard/launch.sh $n "$@" && echo "launched $n"; }
done_in() { grep -q "$2" results/logs/$1.log 2>/dev/null; }
done_in p56_trainq TRAINQ56_DONE || L p56_trainq 8G --env opman_gpu -- bash scripts/v56/trainq56.sh
done_in p56_screenq SCREEN56_DONE || L p56_screenq 1G --env opman -- bash scripts/v56/screenq56.sh
[ -f scripts/v56/stages56.sh ] && source scripts/v56/stages56.sh          # later stages (collection, retraining, Dev55, confirmation) append here
echo "$(date +%H:%M:%S) RESUME56_DONE"
