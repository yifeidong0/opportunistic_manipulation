#!/usr/bin/env bash
# Phase 5.5 Route B final: Bfinal = Bcomb2_all recipe trained on Bnew data + aggregation round-1 branch stores (learner-visited states of the
# B-newdata MPC on training roots 1400-1411, every candidate simulated). Waits for the aggregation rollouts to finish.
set -u; cd "$(dirname "$0")/../.."
for u in bdex-p55_bagg1_reorient bdex-p55_bagg1_reposition bdex-p55_bagg1_repose; do while systemctl --user is-active --quiet $u; do sleep 20; done; done
D=results/phase_5_5/wm/data/Bfin; M=results/phase_5_5/wm/models
export JOBS="wm|$M/Bfinal|--roots,$D,--head,mix,--prim,--prec-w,3,--rank-w,0.5,--rank-groups,4,--relabel,1,--rank-src,results/phase_5_5/data/t0,results/phase_5_5/data/bagg,--rank-val,results/phase_5_5/eval/dev55"
exec bash scripts/v55/gpuq55.sh
