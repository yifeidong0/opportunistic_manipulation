#!/usr/bin/env bash
# Chain the opportunistic-play queues: collections -> world models -> evaluations (each queue is a guarded unit).
cd "$(dirname "$0")/.."
wait_unit() { while systemctl --user is-active --quiet "bdex-$1"; do sleep 30; done; }
wait_prefix() { while [ "$(systemctl --user list-units "bdex-$1*" --no-legend --state=active | wc -l)" -gt 0 ]; do sleep 30; done; }
wait_unit op_queue_collect; wait_prefix op_s; echo "$(date) collections done"
scripts/guard/launch.sh op_queue_wm 1G -- python scripts/guard/queue.py jobs/oplay_wm.txt --parallel 5 --global-prefix op_s
wait_unit op_queue_wm; wait_prefix op_s; echo "$(date) world models done"
scripts/guard/launch.sh op_queue_eval 1G -- python scripts/guard/queue.py jobs/oplay_eval.txt --parallel 6 --global-prefix op_s
wait_unit op_queue_eval; wait_prefix op_s; echo "$(date) evaluations done"
