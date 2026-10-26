#!/usr/bin/env bash
while systemctl --user list-units 'bdex-tf_*' --no-pager --plain | grep -q 'bdex-tf_'; do sleep 20; done
exec python scripts/guard/queue.py jobs/tool_db.txt --parallel 1 --min-free-gb 8
