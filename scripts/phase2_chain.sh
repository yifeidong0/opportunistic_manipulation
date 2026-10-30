#!/usr/bin/env bash
# Phase 2 orchestration: (1) release ablation-arm jobs to a live queue file once their snapshot exists, (2) after the sequence, run OOD cells.
cd "$(dirname "$0")/.."
LIVE=jobs/p2_ablations_live.txt; [ -f $LIVE ] || echo "# released ablation jobs" > $LIVE
while systemctl --user is-active --quiet bdex-p2_queue_seq; do
  grep '^p2_abl_' jobs/p2_ablations.txt | while read -r line; do
    name=$(echo "$line" | cut -d' ' -f1); snap=$(echo "$line" | grep -o 'results/oplay2/seq/[0-9_a-z-]*/wm_snapshot' | head -1)
    if [ -n "$snap" ] && [ -f "$snap/ensemble.pt" ] && ! grep -q "^$name " $LIVE; then echo "$line" >> $LIVE; echo "$(date +%H:%M) released $name"; fi
  done
  # the ablation queue runs only while there are released jobs (an empty queue exits immediately); relaunch when needed
  if grep -q '^p2_abl_' $LIVE && ! systemctl --user is-active --quiet bdex-p2_queue_abl; then
    scripts/guard/launch.sh p2_queue_abl 1G -- python scripts/guard/queue.py $LIVE --parallel 2 --global-prefix p2_abl --min-free-gb 6
  fi
  sleep 120
done
echo "$(date) sequence done -> OOD cells"
scripts/guard/launch.sh p2_queue_ood 1G -- python scripts/guard/queue.py jobs/p2_ood.txt --parallel 2 --global-prefix p2_ood --min-free-gb 6
while systemctl --user is-active --quiet bdex-p2_queue_ood || systemctl --user is-active --quiet bdex-p2_queue_abl; do sleep 120; done
echo "$(date) phase 2 queues done"
