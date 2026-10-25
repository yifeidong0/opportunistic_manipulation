#!/usr/bin/env bash
while systemctl --user is-active --quiet bdex-queue-sweep || systemctl --user is-active --quiet bdex-queue-fam; do sleep 30; done
exec python scripts/guard/queue.py jobs/mp_tumble180.txt --parallel 1 --min-free-gb 10
