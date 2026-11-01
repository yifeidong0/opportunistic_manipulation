#!/usr/bin/env bash
# Does longer training help? Same architecture and data as b1, 2.4 times the steps. Checkpoints every 500 steps, so a partial model is usable.
until ! systemctl --user is-active -q bdex-p2b_b1; do sleep 30; done
export V2_ROOTS="results/oplay28b/play/a results/oplay28b/practice/r1 results/oplay28b/practice/r2"
exec bash scripts/v2/wm_rung.sh d0 --steps 24000
