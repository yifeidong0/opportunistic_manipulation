#!/usr/bin/env bash
# wait for the main planning queue, then run the real-video teacher planning queue
while systemctl --user is-active --quiet bdex-queue-cr-plans; do sleep 60; done
exec python scripts/guard/queue.py jobs/cr_plans_real.txt --parallel 1 --min-free-gb 6
