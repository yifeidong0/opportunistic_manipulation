#!/usr/bin/env bash
# When A_DP_SR1 finishes: evaluate its step-13 600 EMA weights (last.pt; schedule-matched to A_DP_S1 step 13 600) on Dev55.
set -u; cd "$(dirname "$0")/../.."
until [ -f results/phase_5_5/models/dp/A_DP_SR1/metrics.json ]; do sleep 20; done
cp results/phase_5_5/models/dp/A_DP_SR1/last.pt results/phase_5_5/models/dp/A_DP_SR1/step13600.pt
bash scripts/v55/devpol55.sh results/phase_5_5/models/dp/A_DP_SR1/step13600.pt A_DP_SR1
