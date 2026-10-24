#!/usr/bin/env bash
# wait for the v2 planning queue, then run the tool-mode variant queue
while systemctl --user is-active --quiet bdex-queue-cr-v2; do sleep 60; done
exec python scripts/guard/queue.py jobs/cr_tools_v2.txt --parallel 1 --min-free-gb 6
