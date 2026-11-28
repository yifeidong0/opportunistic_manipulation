#!/usr/bin/env bash
# Phase 5.8 Gate A training chain (one GPU job at a time; stateless: each step skips an existing model.pt; trainers resume from their checkpoints).
# Waits for GPU < 80 C before each job (laptop GPU throttles at ~90 C while CPU simulator workers run).
#   bash scripts/guard/launch.sh p58_gpuqa 1G --env opman -- bash scripts/v58/gpuqa58.sh
set -u; cd "$(dirname "$0")/../.."
GPY=~/miniconda3/envs/opman_gpu/bin/python; E="OPLAY_DEVICE=cuda PYTHONPATH=src OMP_NUM_THREADS=2"; D=results/phase_5_8/data/ga58.pt; P=results/phase_5_5b/data/grid_pool.pt; M=results/phase_5_8/models
cool() { while [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader,nounits | head -1)" -ge 80 ]; do sleep 20; done; }
run() { local tag=$1 mem=$2; shift 2; [ -f $M/$tag/model.pt ] && return 0; cool; bash scripts/guard/launch.sh p58_t_$tag $mem --env opman_gpu --wait -- env $E python "$@"; [ -f $M/$tag/model.pt ] && echo "$(date +%H:%M:%S) trained $tag" || echo "$(date +%H:%M:%S) FAILED $tag"; }
run GA_L1_MLP 6G scripts/v58/l158.py train --data $D --family mlp --tag GA_L1_MLP
run GA_O_MLP 9G scripts/v58/o58.py mlp --data $D --pool $P --tag GA_O_MLP
run GA_L1_DIT 6G scripts/v58/l158.py train --data $D --family dit --tag GA_L1_DIT
run GA_O_DIT 9G scripts/v58/o58.py dit --data $D --pool $P --tag GA_O_DIT
echo "$(date +%H:%M:%S) GPUQA58_DONE"
