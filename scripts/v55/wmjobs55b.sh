#!/usr/bin/env bash
# Phase 5.5 Route B queue, second part (after p55_gpu2): Bcomb2_all = mixture + precision weight 3 + ranking weight 0.5 with 4 groups and 1 relabeled
# goal per step (Bcomb_all with 8 groups x 3 goals ran at 0.75 s/step and was stopped at step ~1 100), then Bmode_all (mixture only).
set -u; cd "$(dirname "$0")/../.."
D=results/phase_5_5/wm/data/Bnew; M=results/phase_5_5/wm/models
export JOBS="wm|$M/Bcomb2_all|--roots,$D,--head,mix,--prim,--prec-w,3,--rank-w,0.5,--rank-groups,4,--relabel,1,--rank-src,results/phase_5_5/data/t0,--rank-val,results/phase_5_5/eval/dev55"
exec bash scripts/v55/gpuq55.sh
