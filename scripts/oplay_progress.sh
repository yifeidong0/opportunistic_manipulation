#!/usr/bin/env bash
# Every 10 minutes: tile the newest clip of every running condition into results/oplay/progress/progress_latest.mp4
cd "$(dirname "$0")/.."
while true; do python -m opportunistic_play.reporting.progress_video; sleep 600; done
