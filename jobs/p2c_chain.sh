#!/usr/bin/env bash
# clean P2 after the first (flawed) P2 queues and their reruns are done; GPU and CPU queues in parallel
while systemctl --user is-active --quiet bdex-queue-p2-yaw || systemctl --user is-active --quiet bdex-queue-p2-tumble-b || systemctl --user is-active --quiet bdex-p2-rerun-s0; do sleep 60; done
scripts/guard/launch.sh queue-p2c-yaw 1G -- python scripts/guard/queue.py jobs/p2c_yaw.txt --parallel 1 --min-free-gb 6
BDEX_WORKERS=12 exec python scripts/guard/queue.py jobs/p2c_tumble.txt --parallel 1 --min-free-gb 10
