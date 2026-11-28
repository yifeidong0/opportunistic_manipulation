#!/usr/bin/env bash
# Phase 5.5 GPU window 3: D3 = D2 sources + DAgger round-1 T1 labels; A_DP_DA1 = A_DP_SR1's exact SR selection (same match and seed) + all
# successful DAgger label episodes, same 20 000-step schedule stopped at 13 600.
set -u; cd "$(dirname "$0")/../.."
source ~/miniconda3/etc/profile.d/conda.sh; conda activate opman_gpu; export PYTHONPATH=src
[ -f results/phase_5_5/data/dp/D3.npz ] || python scripts/v55/dpdata55.py --src results/phase_5_5/data/t0 results/phase_5_5/data/t1 results/phase_5_5/data/dagger1/labels --tags T0 T1rec T1dag --perturbed-only-tags T1rec --same-as results/phase_5_5/data/dp/D2.json --out results/phase_5_5/data/dp/D3.npz
M=results/phase_5_5/models/dp
export JOBS="dp|$M/A_DP_DA1|--data,results/phase_5_5/data/dp/D3.npz,--model,dp,--subset,SRD,--match,19286,--steps,20000,--stop-at,13600,--bs,512,--lr,3e-4,--eval-every,2000"
exec bash scripts/v55/gpuq55.sh
