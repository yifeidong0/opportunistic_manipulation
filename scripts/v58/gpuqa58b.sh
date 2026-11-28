#!/usr/bin/env bash
# Phase 5.8 Gate A training chain 2 (DECISIONS_58 I11): L1-MLP and L1-DiT with planning-time start transitions (10 % of each batch). Starts after
# the first chain (p58_gpuqa) has finished; stateless (skips an existing model.pt; trainers resume from their checkpoints).
#   bash scripts/guard/launch.sh p58_gpuqa2 1G --env opman -- bash scripts/v58/gpuqa58b.sh
set -u; cd "$(dirname "$0")/../.."
while systemctl --user is-active --quiet bdex-p58_gpuqa.service; do sleep 30; done
E="OPLAY_DEVICE=cuda PYTHONPATH=src OMP_NUM_THREADS=2"; D=results/phase_5_8/data/ga58.pt; M=results/phase_5_8/models
cool() { while [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader,nounits | head -1)" -ge 80 ]; do sleep 20; done; }
run() { local tag=$1 mem=$2; shift 2; [ -f $M/$tag/model.pt ] && return 0; cool; bash scripts/guard/launch.sh p58_t_$tag $mem --env opman_gpu --wait -- env $E python "$@"; [ -f $M/$tag/model.pt ] && echo "$(date +%H:%M:%S) trained $tag" || echo "$(date +%H:%M:%S) FAILED $tag"; }
run GA_L1_MLP_PS 6G scripts/v58/l158.py train --data $D --family mlp --tag GA_L1_MLP_PS --plan-start 0.1
run GA_L1_DIT_PS 6G scripts/v58/l158.py train --data $D --family dit --tag GA_L1_DIT_PS --plan-start 0.1
echo "$(date +%H:%M:%S) GPUQA58B_DONE"
