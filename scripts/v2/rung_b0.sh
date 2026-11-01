#!/usr/bin/env bash
# Waits until the ladder has released the GPU: all data of a training run sits in GPU memory.
until [ -z "$(systemctl --user list-units 'bdex-p2b_rung_a*' --no-legend)" ]; do sleep 30; done
export V2_ROOTS="results/oplay28b/play/a results/oplay28b/practice/r1"
exec bash scripts/v2/wm_rung.sh b0 --steps 10000
