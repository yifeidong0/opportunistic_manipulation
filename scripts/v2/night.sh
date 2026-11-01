#!/usr/bin/env bash
# Fallback so the locked evaluation still runs if the supervising session has stopped. Waits until the time given, does nothing if HOLD exists (the session took over), then freezes from dev data, runs the locked evaluation, the 2.7 baseline on the same trials and the stress suite. scripts/v2/night.sh <epoch seconds>
export OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V2.json PYTHONPATH=src
until [ "$(date +%s)" -ge "$1" ] || [ -f docs/cross_object_2_8b/HOLD ]; do sleep 60; done
[ -f docs/cross_object_2_8b/HOLD ] && exit 0
python scripts/v2/freeze.py || exit 1
bash scripts/v2/run_locked.sh
