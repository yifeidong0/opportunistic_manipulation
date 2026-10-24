#!/usr/bin/env bash
while systemctl --user is-active --quiet bdex-queue-cr-flip || systemctl --user is-active --quiet bdex-queue-cr-flipb; do sleep 60; done
exec python scripts/guard/queue.py jobs/cr_starts.txt --parallel 1 --min-free-gb 6
