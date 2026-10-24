#!/usr/bin/env bash
while systemctl --user is-active --quiet bdex-queue-cr-flip; do sleep 60; done
exec python scripts/guard/queue.py jobs/cr_flip_v3b.txt --parallel 1 --min-free-gb 6
