#!/usr/bin/env bash
# Phase 5.7 item 6: cross-category training data. Privileged teacher (simulator ranking, Ours 5.6 settings = O_geo) on the five tool-object
# combinations a-e of geofullq57.sh with --rank-all --record: every candidate at every visited state is simulated and recorded (same record
# format as the Phase 5.5/5.6 training data, scripts/v55/rank55.Groups). Training roots 1000+ (disjoint from evaluation roots 200-223, 600-647).
# Job list (global order): chunk i = roots 1000+3i..1002+3i, for each combination a-e, for each task -> one q57s.sh call (3 roots). Worker k of K
# runs jobs j with j % K == k, skipping combinations whose recorded candidate count reached TARGET (STOP_<combo> written by count57.py).
#   bash scripts/v57/collect57.sh <k> <K>   (env TARGET=15000)   -> results/phase_5_7/data/geo/<combo>/<task>/T57. Resumable (finished roots skipped).
set -u; cd "$(dirname "$0")/../.."
k=$1; K=$2; TARGET=${TARGET:-15000}; A=docs/cross_effector_wm_5_7/ASSETS_57.json; OUT=results/phase_5_7/data/geo
SET="--arm sim --pool full --max-decisions 24 --kin-check --refine-multi --sel-cost hinge --pool-mult 2 --stop-rot 12 --stop-pos 2.4 --rank-all --record --tag T57 --assets $A"
COMBOS="a_B2_flat|B2|044_flat_screwdriver:g0 b_B2_knife|B2|032_knife:g0 c_FB_phillips|FB|043_phillips_screwdriver:g0 d_OD_marker|OD|040_large_marker:g0 e_CP_wrench|CP|042_adjustable_wrench:g0"
j=0
for i in $(seq 0 299); do
  r0=$((1000 + 3 * i)); roots="$r0,$((r0 + 1)),$((r0 + 2))"
  for c in $COMBOS; do
    IFS='|' read -r combo sys grasp <<< "$c"
    for t in reorient reposition repose; do
      if [ $((j % K)) -eq $k ]; then
        if [ ! -f $OUT/STOP_$combo ]; then
          python3 scripts/v57/count57.py $combo $TARGET > /dev/null
          [ -f $OUT/STOP_$combo ] || bash scripts/v57/q57s.sh $t $roots -- $SET --system $sys --grasp $grasp --out $OUT/$combo
        fi
      fi
      j=$((j + 1))
    done
  done
  all=1; for c in $COMBOS; do [ -f $OUT/STOP_${c%%|*} ] || all=0; done; [ $all -eq 1 ] && break
done
echo "$(date +%H:%M:%S) COLLECT57_DONE worker $k"
