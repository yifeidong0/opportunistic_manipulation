#!/usr/bin/env bash
while systemctl --user is-active --quiet bdex-queue-cr-diverse; do sleep 60; done
exec python scripts/guard/queue.py jobs/cr_cpu_verify2.txt --parallel 1 --min-free-gb 6
