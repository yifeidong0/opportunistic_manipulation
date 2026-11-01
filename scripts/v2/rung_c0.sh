#!/usr/bin/env bash
export V2_ROOTS="results/oplay28b/play/a results/oplay28b/practice/r1"
exec bash scripts/v2/wm_rung.sh c0 --steps 10000 --event-weight 20
