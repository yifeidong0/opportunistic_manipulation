#!/usr/bin/env bash
cd "$(dirname "$0")/.."
until ! systemctl --user is-active --quiet bdex-p28_queue_w1; do sleep 30; done
python scripts/p28_play_stats.py w1 > results/logs/p28_stats_w1.txt 2>&1
python scripts/p28_make_play2.py
exec python scripts/guard/queue.py jobs/p28_play_w2.txt --parallel 6 --global-prefix p28_pl_w2 --min-free-gb 7
