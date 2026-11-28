#!/usr/bin/env bash
# Phase 5.7 one-command resume (after a power loss or a dead unit). 1. integrity check:
#   bash scripts/guard/launch.sh p57_crashcheck 3G --env opman --wait -- python scripts/v55b/crashcheck55b.py --apply --since "YYYY-MM-DD HH:MM" $(ls -d results/phase_5_7/eval/*/*/* 2>/dev/null)
# 2. bash scripts/v57/resume57.sh — restarts every stateless driver whose log lacks its completion line (workers skip finished trials / models).
set -u; cd "$(dirname "$0")/../.."
L() { local n=$1; shift; if systemctl --user is-active --quiet bdex-$n.service; then systemctl --user stop bdex-$n.service; fi; bash scripts/guard/launch.sh $n "$@" && echo "launched $n"; }
done_in() { grep -q "$2" results/logs/$1.log 2>/dev/null; }
done_in p57_trainq TRAINQ57_DONE || L p57_trainq 9G --env opman_gpu -- bash scripts/v57/trainq57.sh
done_in p57_appendq APPENDQ57_DONE || L p57_appendq 1G --env opman -- bash scripts/v57/appendq57.sh
done_in p57_devq DEVQ57_DONE || L p57_devq 1G --env opman -- env MAXU=8 bash scripts/v57/devq57.sh
[ -f scripts/v57/stages57.sh ] && source scripts/v57/stages57.sh
echo "$(date +%H:%M:%S) RESUME57_DONE"
