#!/usr/bin/env bash
# Phase 5.8 Gate A while CUDA is unavailable (GPU fault after the 16:06-16:42 suspend; DECISIONS_58 I8): outcome MLP trained on CPU (opman env,
# 4 threads), then offline evaluation of the MLP models on CPU. Stateless (skips existing model.pt / evaluated tags).
#   bash scripts/guard/launch.sh p58_cpuqa 1G --env opman -- bash scripts/v58/cpuqa58.sh
set -u; cd "$(dirname "$0")/../.."
D=results/phase_5_8/data/ga58.pt; P=results/phase_5_5b/data/grid_pool.pt; M=results/phase_5_8/models
[ -f $M/GA_O_MLP/model.pt ] || bash scripts/guard/launch.sh p58_t_GA_O_MLP 9G --env opman --wait -- env OPLAY_DEVICE=cpu OMP_NUM_THREADS=4 PYTHONPATH=src python scripts/v58/o58.py mlp --data $D --pool $P --tag GA_O_MLP
[ -f $M/GA_O_MLP/model.pt ] && echo "$(date +%H:%M:%S) trained GA_O_MLP" || echo "$(date +%H:%M:%S) FAILED GA_O_MLP"
bash scripts/guard/launch.sh p58_evalA_mlp 9G --env opman --wait -- env OPLAY_DEVICE=cpu OMP_NUM_THREADS=4 PYTHONPATH=src python scripts/v58/eval58.py --data $D --pool $P --models GA_L1_MLP,GA_O_MLP --out results/phase_5_8/analysis/gateA_offline.json
echo "$(date +%H:%M:%S) CPUQA58_DONE"
