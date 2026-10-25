#!/usr/bin/env bash
while systemctl --user is-active --quiet bdex-queue-p2g-cpu || systemctl --user is-active --quiet bdex-queue-p2h-cpu; do sleep 30; done
exec python scripts/guard/queue.py jobs/p2i_yaw9625.txt --parallel 1 --min-free-gb 10
