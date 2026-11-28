#!/usr/bin/env bash
# Phase 5.8 one-command resume after a crash / power loss (stateless: every stage checks outputs on disk, never queue state).
#   bash scripts/v58/resume58.sh
# Stage B-data: Gate B collection workers (collect58.sh, K=12) are relaunched when not every STOP file exists and no p58_k_ unit runs.
set -u; cd "$(dirname "$0")/../.."
F=/sys/fs/cgroup/user.slice/user-1000.slice/user@1000.service/bdex.slice
anon() { awk '/^anon /{print int($2/1e9)}' $F/memory.stat 2>/dev/null || echo 0; }
nrun() { systemctl --user list-units --plain --no-legend "bdex-$1*" | grep -c running; }
K=12; all=1; for c in c_FB_phillips d_OD_marker e_CP_wrench a_B2_flat; do [ -f results/phase_5_8/data/gb/STOP_$c ] || all=0; done
if [ $all -eq 0 ]; then
  for k in $(seq 0 $((K - 1))); do
    systemctl --user is-active --quiet bdex-p58_k_$k.service && continue
    while [ $(anon) -ge 11 ]; do sleep 15; done
    bash scripts/guard/launch.sh p58_k_$k 3G --env opman -- bash scripts/v58/collect58.sh $k $K && echo "$(date +%H:%M:%S) launched p58_k_$k"; sleep 10
  done
fi
echo "$(date +%H:%M:%S) RESUME58 stages checked"
