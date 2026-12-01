#!/usr/bin/env bash
# 2026-12-01 00:00 (user, 11-30 23:35): the laptop stops the Phase 6.1 collection of the paper data and starts the Phase 6.2 coverage-driven
# play baseline (EXECUTION_62.md experiment E3.1): all 1 206 cells, layers of 100 up to 500, root base 70000. Running Phase 6.1 jobs finish
# their root (the orchestrator stops issuing new ones); the coverage orchestrator's memory gate absorbs the short overlap.
set -u; cd "$(dirname "$0")/../.."
echo "$(date '+%F %T') switch62: stopping Phase 6.1 orchestrator and data-card loop" >> results/logs/p62_switch.log
bash scripts/v61/orch61.sh stop; systemctl --user stop bdex-p61_stats.service 2>/dev/null
P62_ROOT_BASE=70000 P62_MAX_LAYER=500 bash scripts/v62/orch62.sh start
sleep 5; echo "$(date '+%F %T') switch62: bdex-p62c_orch $(systemctl --user is-active bdex-p62c_orch)" >> results/logs/p62_switch.log
