#!/usr/bin/env bash
# Phase 5.5 GPU window 2: build D2 (T0 demonstrations + T1 recovery trials with a labeled perturbation, present at start; T1 demonstrations excluded so that S vs SR isolates recovery data), then
#   A_DP_SR1  Diffusion Policy, subset SR matched to A_DP_S1's 19 286 training windows, 20 000-step schedule stopped at 13 600 (= A_DP_S1)
#   A_BC_S1   Gaussian-mixture BC control on D1 (= A_DP_S1 data), same schedule
set -u; cd "$(dirname "$0")/../.."
source ~/miniconda3/etc/profile.d/conda.sh; conda activate opman_gpu; export PYTHONPATH=src
[ -f results/phase_5_5/data/dp/D2.npz ] || python scripts/v55/dpdata55.py --src results/phase_5_5/data/t0 results/phase_5_5/data/t1 --tags T0 T1rec --perturbed-only-tags T1rec --out results/phase_5_5/data/dp/D2.npz
M=results/phase_5_5/models/dp
export JOBS="dp|$M/A_DP_SR1|--data,results/phase_5_5/data/dp/D2.npz,--model,dp,--subset,SR,--match,19286,--steps,20000,--stop-at,13600,--bs,512,--lr,3e-4,--eval-every,2000 dp|$M/A_BC_S1|--data,results/phase_5_5/data/dp/D1.npz,--model,bc,--subset,S,--steps,20000,--stop-at,13600,--bs,512,--lr,1e-3,--eval-every,2000"
exec bash scripts/v55/gpuq55.sh
