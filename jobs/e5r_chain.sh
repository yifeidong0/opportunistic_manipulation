#!/usr/bin/env bash
while systemctl --user is-active --quiet bdex-queue-e5; do sleep 20; done
exec python scripts/guard/queue.py jobs/e5_requeue.txt --parallel 1 --min-free-gb 10
