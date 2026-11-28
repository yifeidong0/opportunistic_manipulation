#!/usr/bin/env bash
# Phase 5.7 item 6 launcher: K collection workers (collect57.sh), staggered; a worker is launched only while all closed-loop units
# (p56_s_/p56_d_/p56_c_/p57_d_/p57_c_/p57_k_) number < 16 and bdex.slice anonymous memory < 11 GB (DECISIONS H5/H6). Resumable.
#   bash scripts/guard/launch.sh p57_collectq 1G --env opman -- env K=8 TARGET=15000 bash scripts/v57/collectq57.sh
set -u; cd "$(dirname "$0")/../.."
K=${K:-8}; F=/sys/fs/cgroup/user.slice/user-1000.slice/user@1000.service/bdex.slice
nrun() { systemctl --user list-units --plain --no-legend "bdex-$1*" | grep -c running; }
anon() { awk '/^anon /{print int($2/1e9)}' $F/memory.stat; }
tot() { echo $(( $(nrun p56_s_) + $(nrun p56_d_) + $(nrun p56_c_) + $(nrun p57_d_) + $(nrun p57_c_) + $(nrun p57_k_) )); }
for k in $(seq 0 $((K - 1))); do
  systemctl --user is-active --quiet bdex-p57_k_$k.service && continue
  while [ $(tot) -ge 16 ] || [ $(anon) -ge 11 ]; do sleep 20; done
  bash scripts/guard/launch.sh p57_k_$k 5G --env opman -- env TARGET=${TARGET:-15000} bash scripts/v57/collect57.sh $k $K && echo "$(date +%H:%M:%S) launched p57_k_$k"
  sleep 45
done
while [ $(nrun p57_k_) -gt 0 ]; do sleep 120; for c in a_B2_flat b_B2_knife c_FB_phillips d_OD_marker e_CP_wrench; do python3 scripts/v57/count57.py $c ${TARGET:-15000}; done | tr '\n' ';'; echo; done
echo "$(date +%H:%M:%S) COLLECTQ57_DONE"
