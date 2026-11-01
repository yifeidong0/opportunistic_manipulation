#!/usr/bin/env bash
# World model on play plus stretched training objects: does more geometry help on objects it has not seen?
until ! systemctl --user is-active -q bdex-p2b_q2; do sleep 30; done
export V2_ROOTS="results/oplay28b/play/a results/oplay28b/play/v"
exec bash scripts/v2/wm_rung.sh e0 --steps 10000
