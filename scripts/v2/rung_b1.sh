#!/usr/bin/env bash
export V2_ROOTS="results/oplay28b/play/a results/oplay28b/practice/r1 results/oplay28b/practice/r2"
exec bash scripts/v2/wm_rung.sh b1 --steps 10000
