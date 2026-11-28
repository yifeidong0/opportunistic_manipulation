#!/usr/bin/env bash
# Phase 5.5b sequential GPU queue: planning-consistent control (term head) and progressive-overfit runs (H5). Skips finished runs (metrics.json).
set -u; cd "$(dirname "$0")/../.."
source ~/miniconda3/etc/profile.d/conda.sh; conda activate opman_gpu; export PYTHONPATH=src OPLAY_DEVICE=cuda OMP_NUM_THREADS=4
while systemctl --user is-active --quiet bdex-p55b_pc_face2; do sleep 15; done
M=results/phase_5_5b/models
run() { [ -f $M/$1/metrics.json ] || python scripts/v55b/pc55b.py --out $M/$1 "${@:2}"; }
run pc_term --head term
run overfit_g1 --head face --subset 1 --steps 3000 --members 1
run overfit_g10 --head face --subset 10 --steps 3000 --members 1
run overfit_g100 --head face --subset 100 --steps 3000 --members 1
run overfit_g1_term --head term --subset 1 --steps 3000 --members 1
run overfit_g10_term --head term --subset 10 --steps 3000 --members 1
echo "$(date +%H:%M:%S) PCQ_DONE"
