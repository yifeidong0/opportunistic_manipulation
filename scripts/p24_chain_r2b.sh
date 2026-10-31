#!/usr/bin/env bash
cd "$(dirname "$0")/.."
until ! systemctl --user is-active --quiet bdex-p24_queue_r2; do sleep 120; done
exec python scripts/guard/queue.py jobs/p24_r2b.txt --parallel 1 --global-prefix p24_wm --min-free-gb 8
