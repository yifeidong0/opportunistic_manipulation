#!/usr/bin/env bash
# When A_DP_DA1 finishes: freeze its step-13 600 EMA weights (last.pt; schedule-matched to S1 / SR1), then Dev55, RecoveryDev55 and Test55.
set -u; cd "$(dirname "$0")/../.."
M=results/phase_5_5/models/dp/A_DP_DA1
until [ -f $M/metrics.json ]; do sleep 20; done
cp $M/last.pt $M/step13600.pt
bash scripts/guard/launch.sh p55_test_DA1 3G -- bash scripts/v55/test55q.sh dp A_DP_DA1 $M/step13600.pt
bash scripts/v55/devpol55.sh $M/step13600.pt A_DP_DA1
bash scripts/guard/launch.sh p55_rec_DA1 3G -- bash scripts/v55/dprec55.sh $M/step13600.pt A_DP_DA1
