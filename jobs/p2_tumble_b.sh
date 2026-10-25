#!/usr/bin/env bash
while systemctl --user is-active --quiet bdex-queue-p2-tumble; do sleep 30; done
exec python scripts/guard/queue.py jobs/p2_tumble_b.txt --parallel 1 --min-free-gb 10
