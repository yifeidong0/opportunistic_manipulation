#!/usr/bin/env bash
# Phase 6.1 data card + source steering every 30 min (unit p61_stats).
set -u; cd "$(dirname "$0")/../.."
while true; do python3 scripts/v61/stats61.py --adapt || true; sleep 1800; done
