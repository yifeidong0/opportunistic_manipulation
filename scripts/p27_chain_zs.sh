#!/usr/bin/env bash
# Phase 2.7 zero-shot cells after the 2.6 variant cells (CPU / memory budget)
cd "$(dirname "$0")/.."
until ! systemctl --user is-active --quiet bdex-p26_chain; do sleep 300; done
exec python scripts/guard/queue.py jobs/p27_zeroshot.txt --parallel 3 --global-prefix p27_zs --min-free-gb 8
