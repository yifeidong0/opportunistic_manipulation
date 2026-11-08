#!/usr/bin/env bash
# Phase 3.2: when every panel render unit has finished -> stack the 3x3 mosaics from the panels (scripts/v32/stack32.sh).
cd "$(dirname "$0")/../../.."
while systemctl --user list-units 'bdex-q32_vid2*' 'bdex-p32v*' --no-legend --plain | grep -q "running\|activating"; do sleep 30; done
date '+%H:%M panel units finished'
bash scripts/v32/stack32.sh
date '+%H:%M mosaics stacked'
