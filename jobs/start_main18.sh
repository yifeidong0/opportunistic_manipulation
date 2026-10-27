#!/usr/bin/env bash
# start the queue only when at most one planning job is still running (avoid overlap -> systemd-oomd kills)
while [ "$(systemctl --user list-units 'bdex-g[ABCDV]*' --no-pager --plain | grep -c running)" -gt 1 ]; do sleep 20; done
exec python scripts/guard/queue.py jobs/gct_main.txt --parallel 3 --min-free-gb 10
