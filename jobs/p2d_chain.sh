#!/usr/bin/env bash
while systemctl --user is-active --quiet bdex-queue-p2c-cpu; do sleep 30; done
exec python scripts/guard/queue.py jobs/p2d_yaw.txt --parallel 1 --min-free-gb 10
