#!/usr/bin/env bash
# After A_DP_S1 finishes: freeze a copy of its best checkpoint and evaluate it on Smoke55 + Dev55 (one unit per task).
set -u; cd "$(dirname "$0")/../.."
M=results/phase_5_5/models/dp/A_DP_S1
until [ -f $M/metrics.json ]; do sleep 20; done
cp $M/best.pt $M/frozen_eval.pt
for t in reorient reposition repose; do bash scripts/guard/launch.sh p55_ev_dps1_$t 3G -- bash scripts/v55/dpevaltask55.sh $M/frozen_eval.pt A_DP_S1 $t; done
