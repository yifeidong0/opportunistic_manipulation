#!/bin/bash
# Phase 3.6 queue chain: launches the queues below in order whenever the running Phase 3.6 worker count allows it (cap 11 workers,
# every queue itself honours --min-free-gb 14). A queue is launched once (marker file results/phase_3_6/chain/<name>.launched);
# resume after power loss: regenerate the job list with scripts/v36/jobs36.py (it skips finished outputs) and re-run this script.
# Usage: scripts/guard/launch.sh q36_chain 1G -- bash scripts/v36/chain36.sh
cd /home/yif/Documents/KTH/git/opportunistic_manipulation
CAP=${CAP:-11}; M=results/phase_3_6/chain; mkdir -p $M
# name|job list|parallel
Q="q36_crosstest32|jobs/p36_crosstest32_ours36.txt|3
q36_wf_test32|jobs/p36_wf_test32.txt|1
q36_factorial144|jobs/p36_factorial144_ours36.txt|2
q36_core_pddm36|jobs/p36_core_pddm36_60.txt|2
q36_core_kpam36|jobs/p36_core_kpam36.txt|1
q36_core_ours36_w32|jobs/p36_core_ours36_w32.txt|2
q36_smoke_ours36_rand|jobs/p36_smoke_ours36_rand.txt|1
q36_smoke_kpam36|jobs/p36_smoke_kpam36.txt|1"
while true; do
  # reserved workers = sum of --parallel over the active Phase 3.6 queue units (not the momentary worker count, which dips between jobs)
  n=0; for u in $(systemctl --user list-units 'bdex-q36_*' --no-legend --plain 2>/dev/null | grep -v q36_chain | awk '{print $1}'); do p=$(systemctl --user show $u -p ExecStart 2>/dev/null | grep -o 'parallel [0-9]*' | head -1 | awk '{print $2}'); n=$((n + ${p:-0})); done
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
