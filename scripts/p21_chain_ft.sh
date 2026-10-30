#!/usr/bin/env bash
cd "$(dirname "$0")/.."
while systemctl --user is-active --quiet bdex-p21_queue_wm || systemctl --user is-active --quiet bdex-p21_queue_c; do sleep 30; done
[ -f results/oplay21/wm/big/metrics.json ] || { echo "big model missing"; exit 1; }
scripts/guard/launch.sh p21_queue_ft 1G -- python scripts/guard/queue.py jobs/p21_wm_ft.txt --parallel 1 --global-prefix p21_wm_bigc --min-free-gb 6
sleep 30; while systemctl --user is-active --quiet bdex-p21_queue_ft; do sleep 30; done
scripts/guard/launch.sh p21_queue_post_ft 1G -- python scripts/guard/queue.py jobs/p21_post_ft.txt --parallel 3 --global-prefix p21_ft --min-free-gb 6
