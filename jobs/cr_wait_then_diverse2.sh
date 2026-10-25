#!/usr/bin/env bash
while systemctl --user is-active --quiet bdex-queue-cr-diverse || systemctl --user is-active --quiet bdex-rerecord_batch; do sleep 60; done
exec python scripts/guard/queue.py jobs/cr_diverse2.txt --parallel 1 --min-free-gb 6
