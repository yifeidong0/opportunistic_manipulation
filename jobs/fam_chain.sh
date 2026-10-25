#!/usr/bin/env bash
while systemctl --user is-active --quiet bdex-queue-sweep; do sleep 30; done
exec python scripts/guard/queue.py jobs/fam_tumble.txt --parallel 1 --min-free-gb 10
