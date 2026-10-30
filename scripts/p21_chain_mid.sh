#!/usr/bin/env bash
cd "$(dirname "$0")/.."
until [ -f results/oplay21/wm/mid/metrics.json ]; do sleep 30; done
scripts/guard/launch.sh p21_queue_post_mid 1G -- python scripts/guard/queue.py jobs/p21_post_mid.txt --parallel 3 --global-prefix p21_mid --min-free-gb 6
