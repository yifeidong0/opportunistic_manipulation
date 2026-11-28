#!/usr/bin/env bash
# Phase 5.8 Gate B data (EXECUTION_58 §2 Gate B; DECISIONS_58 I3-I5): privileged teacher (simulator ranking, Ours 5.6 settings = 5.7 O_geo / T57)
# with --rank-all --record --branch-out --perturb 0 on three training combinations c_FB_phillips, d_OD_marker, e_CP_wrench and the held-out
# combination a_B2_flat (validation / transfer only). Every simulated candidate is stored twice: its planning-time inputs + terminal outcome in the
# record (root_XXX_dec.npz, read by rank55.Groups / pc55b.build) and its full per-tick trajectory in a branch store (scripts/v54/branch54.py), one
# branch-store run per job. Training roots 2000+ (disjoint from every earlier phase: 200-223, 600-671, 1000-1999). Job list: chunk i = roots
# 2000+3i..2002+3i, for each combination, for each task; worker k of K runs jobs j with j % K == k, skipping combinations whose count reached its
# target (STOP_<combo>, count58.py). Resumable: mpc57s skips finished roots; the branch store skips roots it already holds.
#   bash scripts/v58/collect58.sh <k> <K>  -> results/phase_5_8/data/gb/<combo>/<task>/T58 (records), results/phase_5_8/data/gb_br/<combo>/<task>/c<i> (per-tick)
set -u; cd "$(dirname "$0")/../.."
k=$1; K=$2; A=docs/cross_effector_wm_5_7/ASSETS_57.json; OUT=results/phase_5_8/data/gb; BR=results/phase_5_8/data/gb_br
SET="--arm sim --pool full --max-decisions 24 --kin-check --refine-multi --sel-cost hinge --pool-mult 2 --stop-rot 12 --stop-pos 2.4 --rank-all --record --perturb 0 --tag T58 --assets $A"
COMBOS="c_FB_phillips|FB|043_phillips_screwdriver:g0|8000 d_OD_marker|OD|040_large_marker:g0|8000 e_CP_wrench|CP|042_adjustable_wrench:g0|8000 a_B2_flat|B2|044_flat_screwdriver:g0|3000"
j=0
for i in $(seq 0 299); do
  r0=$((2000 + 3 * i)); roots="$r0,$((r0 + 1)),$((r0 + 2))"
  for c in $COMBOS; do
    IFS='|' read -r combo sys grasp target <<< "$c"
    for t in reorient reposition repose; do
      if [ $((j % K)) -eq $k ] && [ ! -f $OUT/STOP_$combo ]; then
        python3 scripts/v58/count58.py $combo $target > /dev/null
        [ -f $OUT/STOP_$combo ] || bash scripts/v57/q57s.sh $t $roots -- $SET --system $sys --grasp $grasp --out $OUT/$combo --branch-out $BR/$combo/$t/c$i
      fi
      j=$((j + 1))
    done
  done
  all=1; for c in $COMBOS; do [ -f $OUT/STOP_${c%%|*} ] || all=0; done; [ $all -eq 1 ] && break
done
echo "$(date +%H:%M:%S) COLLECT58_DONE worker $k"
