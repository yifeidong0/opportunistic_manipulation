#!/usr/bin/env bash
# Phase 5.8 Gate B training chain (GPU, one job at a time, after the Gate A chains): outcome MLP and DiT at geometry levels G0-G3
# (scripts/v58/trainb58.py; DECISIONS_58 I15-I16), then the offline evaluation (GPU, free after the trainings) (in-domain validation c/d/e, held-out combination a).
# Stateless: trainings skip an existing model.pt and resume from train_ckpt.pt; the evaluation skips evaluated tags.
#   bash scripts/guard/launch.sh p58_gbq 1G --env opman -- bash scripts/v58/gbq58.sh
set -u; cd "$(dirname "$0")/../.."
while systemctl --user is-active --quiet bdex-p58_gpuqa2.service; do sleep 30; done
M=results/phase_5_8/models; E="OPLAY_DEVICE=cuda PYTHONPATH=src OMP_NUM_THREADS=2"
cool() { while [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader,nounits | head -1)" -ge 80 ]; do sleep 20; done; }
run() { local tag=$1; shift; [ -f $M/$tag/model.pt ] && return 0; cool; bash scripts/guard/launch.sh p58_t_$tag 8G --env opman_gpu --wait -- env $E python scripts/v58/trainb58.py train --tag $tag "$@"; [ -f $M/$tag/model.pt ] && echo "$(date +%H:%M:%S) trained $tag" || echo "$(date +%H:%M:%S) FAILED $tag"; }
for l in 0 1 2 3; do run GB_O_MLP_G$l --family o_mlp --level $l; done
for l in 0 1 2 3; do run GB_O_DIT_G$l --family o_dit --level $l; done
T=$(for f in MLP DIT; do for l in 0 1 2 3; do printf "GB_O_%s_G%s," $f $l; done; done); T=${T%,}
cool; bash scripts/guard/launch.sh p58_evb 12G --env opman_gpu --wait -- env OPLAY_DEVICE=cuda OMP_NUM_THREADS=4 PYTHONPATH=src python scripts/v58/trainb58.py eval --tags $T
echo "$(date +%H:%M:%S) GBQ58_DONE"
