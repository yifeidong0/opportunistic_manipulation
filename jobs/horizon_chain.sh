#!/usr/bin/env bash
while systemctl --user is-active --quiet bdex-queue-p2i-cpu; do sleep 20; done
exec python scripts/guard/queue.py jobs/horizon_yaw.txt --parallel 1 --min-free-gb 8
