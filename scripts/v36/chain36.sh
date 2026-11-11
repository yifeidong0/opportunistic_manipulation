#!/bin/bash
# Phase 3.6 queue chain: launches the queues below in order whenever the running Phase 3.6 worker count allows it (cap 11 workers,
# every queue itself honours --min-free-gb 14). A queue is launched once (marker file results/phase_3_6/chain/<name>.launched);
# resume after power loss: regenerate the job list with scripts/v36/jobs36.py (it skips finished outputs) and re-run this script.
# Usage: scripts/guard/launch.sh q36_chain 1G -- bash scripts/v36/chain36.sh
cd /home/yif/Documents/KTH/git/opportunistic_manipulation
CAP=${CAP:-11}; M=results/phase_3_6/chain; mkdir -p $M
# name|job list|parallel
Q="q36_crossdev_ours36|jobs/p36_crossdev_ours36.txt|5
q36_wf_dev|jobs/p36_wf_dev.txt|2
q36_smoke_kpam36|jobs/p36_smoke_kpam36.txt|1
q36_core_pddm36|jobs/p36_core_pddm36.txt|2
q36_core_kpam36|jobs/p36_core_kpam36.txt|1
q36_core_ours36_w32|jobs/p36_core_ours36_w32.txt|2
q36_smoke_ours36_rand|jobs/p36_smoke_ours36_rand.txt|1
q36_smoke_ours36_u_c|jobs/p36_smoke_ours36_u.txt|1
q36_smoke_ours36_e0_c|jobs/p36_smoke_ours36_e0.txt|1
q36_smoke_ours36_legacyfilter_c|jobs/p36_smoke_ours36_legacyfilter.txt|1"
while true; do
  n=$(systemctl --user list-units 'bdex-p36*' --no-legend --plain 2>/dev/null | grep -c running)
  echo "$(date '+%H:%M:%S') workers $n"
  echo "$Q" | while IFS='|' read -r name list par; do
    [ -f $M/$name.launched ] && continue
    [ -f "$list" ] || continue
    if [ $((n + par)) -le $CAP ]; then
      scripts/guard/launch.sh $name 1G -- python scripts/guard/queue.py $list --parallel $par --min-free-gb 14 && date > $M/$name.launched && echo "launched $name x$par"
      n=$((n + par))
    else
      break
    fi
  done
  sleep 90
done
