#!/usr/bin/env bash
# Resume helper for the E23 controls: wait until the N = 10 000 grid has finished (SWEEP55B_DONE in the sweepcl log, or neither p55b_sweepcl
# nor any grid lane running), then run scripts/v55b/ctlq55b.sh (resumable). Launched by scripts/v55b/resume55b.sh as unit p55b_ctlq.
set -u; cd "$(dirname "$0")/../.."
nrun() { systemctl --user list-units --plain --no-legend "bdex-$1*" | grep -c running; }
until grep -q SWEEP55B_DONE results/logs/p55b_sweepcl.log 2>/dev/null || { [ $(nrun p55b_sweepcl) -eq 0 ] && [ $(nrun p55b_sweepq) -eq 0 ]; }; do sleep 30; done
exec bash scripts/v55b/ctlq55b.sh
