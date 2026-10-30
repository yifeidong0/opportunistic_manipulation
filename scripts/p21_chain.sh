#!/usr/bin/env bash
# Phase 2.1 orchestration: play pass B -> shared-model training (2 parallel) -> tests + skill-MPC evals with the new models.
cd "$(dirname "$0")/.."
while systemctl --user is-active --quiet bdex-p21_queue_b; do sleep 20; done
echo "$(date +%H:%M) pass B done -> training"
scripts/guard/launch.sh p21_queue_wm 1G -- python scripts/guard/queue.py jobs/p21_wm.txt --parallel 2 --global-prefix p21_wm --min-free-gb 6
sleep 30
while systemctl --user is-active --quiet bdex-p21_queue_wm; do sleep 30; done
echo "$(date +%H:%M) training done -> post tests and evals"
scripts/guard/launch.sh p21_queue_post 1G -- python scripts/guard/queue.py jobs/p21_post.txt --parallel 4 --global-prefix p21_t --min-free-gb 6
