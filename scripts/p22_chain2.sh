#!/usr/bin/env bash
# Phase 2.2 chain 2: fine-tuned model ready -> eval B (in-domain learned selectors) ; few-shot calibration play -> OOD evals (zero- and few-shot).
cd "$(dirname "$0")/.."
while [ ! -f results/oplay22/wm/bigft/metrics.json ]; do sleep 30; done
echo "$(date +%H:%M) bigft ready -> eval B + few-shot play"
scripts/guard/launch.sh p22_queue_eb 1G -- python scripts/guard/queue.py jobs/p22_eval_b.txt --parallel 3 --global-prefix p22_eb --min-free-gb 5
scripts/guard/launch.sh p22_queue_few 1G -- python scripts/guard/queue.py jobs/p22_play_few.txt --parallel 3 --global-prefix p22_few --min-free-gb 5
sleep 60
while systemctl --user is-active --quiet bdex-p22_queue_few; do sleep 20; done
echo "$(date +%H:%M) few-shot play done -> OOD evals"
scripts/guard/launch.sh p22_queue_ood 1G -- python scripts/guard/queue.py jobs/p22_eval_ood.txt --parallel 3 --global-prefix p22_ood --min-free-gb 5
while systemctl --user is-active --quiet bdex-p22_queue_eb; do sleep 30; done
echo "$(date +%H:%M) eval B done -> long-horizon cells"
scripts/guard/launch.sh p22_queue_long 1G -- python scripts/guard/queue.py jobs/p22_eval_long.txt --parallel 3 --global-prefix p22_long --min-free-gb 5
