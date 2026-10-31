#!/usr/bin/env bash
# wait for the G5 play pass, then run the grown-library evaluation cells
cd "$(dirname "$0")/.."
until ! systemctl --user is-active --quiet bdex-p24_queue_r62; do sleep 120; done
exec python scripts/guard/queue.py jobs/p24_r6eval.txt --parallel 4 --global-prefix p24_r6e --min-free-gb 8
