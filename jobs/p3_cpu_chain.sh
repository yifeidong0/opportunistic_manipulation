#!/usr/bin/env bash
while systemctl --user is-active --quiet bdex-queue-p2d-cpu; do sleep 60; done
exec python scripts/guard/queue.py jobs/p3_cpu.txt --parallel 1 --min-free-gb 10
