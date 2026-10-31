#!/usr/bin/env bash
cd "$(dirname "$0")/.."
while systemctl --user is-active --quiet bdex-p24_queue_r1 || systemctl --user is-active --quiet bdex-p24_queue_r3; do sleep 60; done
echo "$(date +%H:%M) R1/R3 done -> resume R1b (3) and R6 (2)"
scripts/guard/launch.sh p24_queue_r1b2 1G -- python scripts/guard/queue.py jobs/p24_r1b.txt --parallel 3 --global-prefix p24_r1b_ --min-free-gb 8
scripts/guard/launch.sh p24_queue_r62 1G -- python scripts/guard/queue.py jobs/p24_r6.txt --parallel 2 --global-prefix p24_g5fp_ --min-free-gb 8
