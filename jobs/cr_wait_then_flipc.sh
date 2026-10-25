#!/usr/bin/env bash
while systemctl --user is-active --quiet bdex-queue-cr-flipb || systemctl --user is-active --quiet bdex-queue-cr-starts; do sleep 60; done
exec python scripts/guard/queue.py jobs/cr_flip_v3c.txt --parallel 1 --min-free-gb 6
