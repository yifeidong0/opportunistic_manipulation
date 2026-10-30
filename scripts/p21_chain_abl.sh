#!/usr/bin/env bash
cd "$(dirname "$0")/.."
while systemctl --user is-active --quiet bdex-p21_queue_b; do sleep 20; done
scripts/guard/launch.sh p21_queue_abl 1G -- python scripts/guard/queue.py jobs/p21_abl.txt --parallel 2 --global-prefix p21_abl --min-free-gb 6
