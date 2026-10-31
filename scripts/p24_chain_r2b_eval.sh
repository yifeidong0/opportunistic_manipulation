#!/usr/bin/env bash
cd "$(dirname "$0")/.."
until [ -f results/oplay24/wm/w768g5/metrics.json ] || ! systemctl --user is-active --quiet bdex-p24_wm_w768g5; do sleep 120; done
[ -f results/oplay24/wm/w768g5/metrics.json ] || { echo "w768g5 training did not finish"; exit 1; }
exec python scripts/guard/queue.py jobs/p24_r2b_eval.txt --parallel 4 --global-prefix p24_r2be --min-free-gb 8
