#!/usr/bin/env bash
cd "$(dirname "$0")/.."
until ! systemctl --user is-active --quiet bdex-p25_chain; do sleep 300; done
exec python scripts/guard/queue.py jobs/p27_play_b.txt --parallel 4 --global-prefix p27_play --min-free-gb 8
