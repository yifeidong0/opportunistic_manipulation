#!/usr/bin/env bash
# Second chain: once the world-model queue has finished, run the jaw->apple transfer queue beside the evaluation queue.
cd "$(dirname "$0")/.."
wait_unit() { while systemctl --user is-active --quiet "bdex-$1"; do sleep 30; done; }
while ! systemctl --user is-active --quiet bdex-op_queue_wm; do sleep 30; done      # wait until the WM queue has started
wait_unit op_queue_wm; echo "$(date) wm queue done -> transfer"
scripts/guard/launch.sh op_queue_tr 1G -- python scripts/guard/queue.py jobs/oplay_tr.txt --parallel 3 --global-prefix op_tr --min-free-gb 6
wait_unit op_queue_tr; echo "$(date) transfer done"
