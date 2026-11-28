#!/usr/bin/env bash
# Phase 5.5 Route B training jobs (sequential GPU queue via gpuq55.sh). All use the Full54 step budget (6 000 steps) and trainer defaults.
#   Bnew_cap   data-only control, Full54 recipe (--head term --prim), train pool capped to Full54's 8 344 episodes (play + T0 teacher branches)
#   Bnew_all   data-only control on all new data (partner of the combined model)
#   Bmode_all  + mixture decoder over settled-end outcomes (--head mix)
#   Bcomb_all  + small-motion precision weight 3 + same-root goal-cost ranking loss 0.5 on recorded T0 groups (relabel 2)
set -u; cd "$(dirname "$0")/../.."
D=results/phase_5_5/wm/data/Bnew; M=results/phase_5_5/wm/models
export JOBS="wm|$M/Bnew_cap|--roots,$D,--head,term,--prim,--cap-like,results/phase_5_4/wm/models/F_hybrid_term_A1 wm|$M/Bnew_all|--roots,$D,--head,term,--prim wm|$M/Bcomb_all|--roots,$D,--head,mix,--prim,--prec-w,3,--rank-w,0.5,--rank-src,results/phase_5_5/data/t0,--rank-val,results/phase_5_5/eval/dev55 wm|$M/Bmode_all|--roots,$D,--head,mix,--prim"
exec bash scripts/v55/gpuq55.sh
