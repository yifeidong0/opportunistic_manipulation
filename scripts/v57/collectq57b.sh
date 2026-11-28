#!/usr/bin/env bash
# Phase 5.7 item 6 backfill launcher (DECISIONS H12): every 60 s, (re)launch one pool-B worker p57_k_b<k> (collect57b.sh) that is not running
# while all closed-loop units < 17 and bdex.slice anonymous memory < 11 GB; ends when every combination has its STOP file. Resumable.
#   bash scripts/guard/launch.sh p57_collectqb 1G --env opman -- env KB=8 TARGET=15000 bash scripts/v57/collectq57b.sh
set -u; cd "$(dirname "$0")/../.."
KB=${KB:-8}; F=/sys/fs/cgroup/user.slice/user-1000.slice/user@1000.service/bdex.slice; OUT=results/phase_5_7/data/geo
nrun() { systemctl --user list-units --plain --no-legend "bdex-$1*" | grep -c running; }
anon() { awk '/^anon /{print int($2/1e9)}' $F/memory.stat; }
tot() { echo $(( $(nrun p56_s_) + $(nrun p56_d_) + $(nrun p56_c_) + $(nrun p57_d_) + $(nrun p57_c_) + $(nrun p57_k_) )); }
while true; do
  n=0; for c in a_B2_flat b_B2_knife c_FB_phillips d_OD_marker e_CP_wrench; do [ -f $OUT/STOP_$c ] && n=$((n + 1)); done; [ $n -eq 5 ] && break
  for k in $(seq 0 $((KB - 1))); do
    systemctl --user is-active --quiet bdex-p57_k_b$k.service && continue
    if [ $(tot) -lt 17 ] && [ $(anon) -lt 11 ]; then bash scripts/guard/launch.sh p57_k_b$k 5G --env opman -- env TARGET=${TARGET:-15000} bash scripts/v57/collect57b.sh $k $KB && echo "$(date +%H:%M:%S) launched p57_k_b$k"; sleep 30; fi
    break
  done
  sleep 60
done
while [ $(nrun p57_k_b) -gt 0 ]; do sleep 60; done
echo "$(date +%H:%M:%S) COLLECTQ57B_DONE"
