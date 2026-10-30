#!/usr/bin/env bash
# Phase 2.2 orchestration: G1 play -> (models: fine-tune + from scratch) + eval A (library / oracle / random) -> experience-reuse passes.
cd "$(dirname "$0")/.."
while systemctl --user is-active --quiet bdex-p22_queue_g1 || systemctl --user is-active --quiet bdex-p22_queue_g1b; do sleep 20; done
echo "$(date +%H:%M) G1 done -> models + eval A"
scripts/guard/launch.sh p22_queue_wm 1G -- python scripts/guard/queue.py jobs/p22_wm.txt --parallel 2 --global-prefix p22_wm --min-free-gb 6
scripts/guard/launch.sh p22_queue_ea 1G -- python scripts/guard/queue.py jobs/p22_eval_a.txt --parallel 2 --global-prefix p22_ea --min-free-gb 5
sleep 60
while systemctl --user is-active --quiet bdex-p22_queue_ea; do sleep 30; done; exit 0
echo "$(date +%H:%M) eval A done -> seeded play"
scripts/guard/launch.sh p22_queue_seed 1G -- python scripts/guard/queue.py jobs/p22_play_seed.txt --parallel 2 --global-prefix p22_s --min-free-gb 5
