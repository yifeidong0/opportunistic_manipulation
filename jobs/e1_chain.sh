#!/usr/bin/env bash
while systemctl --user is-active --quiet bdex-queue-sweep || systemctl --user is-active --quiet bdex-queue-fam || systemctl --user is-active --quiet bdex-queue-mp; do sleep 30; done
exec python scripts/guard/queue.py jobs/e1_robust.txt --parallel 1 --min-free-gb 10
