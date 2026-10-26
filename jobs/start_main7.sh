#!/usr/bin/env bash
# wait until at most 2 planning jobs run (memory: ~0.76 GB per pool worker), then run the queue with 3 parallel jobs x 4 workers
while [ "$(systemctl --user list-units 'bdex-g[ABC]_*' --no-pager --plain | grep -c running)" -gt 2 ]; do sleep 30; done
exec python scripts/guard/queue.py jobs/gct_main.txt --parallel 3 --min-free-gb 9
