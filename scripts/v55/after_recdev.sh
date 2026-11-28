#!/usr/bin/env bash
# RecoveryDev55: build disturbed start files from the T0 perturbation runs, then evaluate A_DP_S1 and A_DP_SR1 (step 13 600) from them.
set -u; cd "$(dirname "$0")/../.."
source ~/miniconda3/etc/profile.d/conda.sh; conda activate opman
PYTHONPATH=src python scripts/v55/mkstarts55.py --src results/phase_5_5/eval/recdev55 --tag T0rec1 --out results/phase_5_5/eval/recdev55/starts
bash scripts/guard/launch.sh p55_rec_S1 3G -- bash scripts/v55/dprec55.sh results/phase_5_5/models/dp/A_DP_S1/step13600.pt A_DP_S1
bash scripts/guard/launch.sh p55_rec_SR1 3G -- bash scripts/v55/dprec55.sh results/phase_5_5/models/dp/A_DP_SR1/step13600.pt A_DP_SR1
