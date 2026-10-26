#!/usr/bin/env bash
while systemctl --user is-active --quiet bdex-queue-tooldb; do sleep 30; done
exec python scripts/guard/queue.py jobs/tool_db_requeue.txt --parallel 1 --min-free-gb 10
