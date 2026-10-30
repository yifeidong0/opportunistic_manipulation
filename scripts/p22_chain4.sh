#!/usr/bin/env bash
# Phase 2.2 chain 4: G2 play done -> GPU model g2wide (G1+G2 + all earlier data) -> eval D (final model cells)
cd "$(dirname "$0")/.."
while [ "$(ls results/oplay22/play/g2/*/ds/index.json 2>/dev/null | wc -l)" -lt 15 ] || systemctl --user is-active --quiet bdex-p22_queue_g2; do sleep 30; done
echo "$(date +%H:%M) G2 done -> g2wide training (GPU)"
scripts/guard/launch.sh p22_queue_wm2 1G -- python scripts/guard/queue.py jobs/p22_wm_g2.txt --parallel 1 --global-prefix p22_wm_g2 --min-free-gb 5
sleep 60
while [ ! -f results/oplay22/wm/g2wide/metrics.json ]; do sleep 30; done
echo "$(date +%H:%M) g2wide ready -> eval D"
scripts/guard/launch.sh p22_queue_ed 1G -- python scripts/guard/queue.py jobs/p22_eval_d.txt --parallel 4 --global-prefix p22_ed --min-free-gb 5
