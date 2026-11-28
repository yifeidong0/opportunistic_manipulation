#!/usr/bin/env bash
# Phase 5.7 item 6, backfill collection pool B (DECISIONS H12): same teacher settings, records and stop rule as collect57.sh, but on roots
# 1500+ (pool A, collect57.sh, uses 1000+ and reaches ~1100 at the 15 000 target) and YIELDING: before each job the worker exits if more than
# YIELD (default 18) closed-loop units run, so evaluation units launched by other drivers get the CPU back. Jobs whose three roots are finished
# are skipped without starting python.   bash scripts/v57/collect57b.sh <k> <K>   (env TARGET=15000 R0=1500 YIELD=18)
set -u; cd "$(dirname "$0")/../.."
k=$1; K=$2; TARGET=${TARGET:-15000}; R0=${R0:-1500}; YIELD=${YIELD:-18}; A=docs/cross_effector_wm_5_7/ASSETS_57.json; OUT=results/phase_5_7/data/geo
SET="--arm sim --pool full --max-decisions 24 --kin-check --refine-multi --sel-cost hinge --pool-mult 2 --stop-rot 12 --stop-pos 2.4 --rank-all --record --tag T57 --assets $A"
COMBOS="a_B2_flat|B2|044_flat_screwdriver:g0 b_B2_knife|B2|032_knife:g0 c_FB_phillips|FB|043_phillips_screwdriver:g0 d_OD_marker|OD|040_large_marker:g0 e_CP_wrench|CP|042_adjustable_wrench:g0"
nrun() { systemctl --user list-units --plain --no-legend "bdex-$1*" | grep -c running; }
tot() { echo $(( $(nrun p56_s_) + $(nrun p56_d_) + $(nrun p56_c_) + $(nrun p57_d_) + $(nrun p57_c_) + $(nrun p57_k_) )); }
j=0
for i in $(seq 0 165); do
  r0=$((R0 + 3 * i)); roots="$r0,$((r0 + 1)),$((r0 + 2))"
  for c in $COMBOS; do
    IFS='|' read -r combo sys grasp <<< "$c"
    for t in reorient reposition repose; do
      if [ $((j % K)) -eq $k ] && [ ! -f $OUT/STOP_$combo ]; then
        d=$OUT/$combo/$t/T57; fin=1; for r in ${roots//,/ }; do [ -f $d/root_$(printf %03d $r).json ] || fin=0; done
        if [ $fin -eq 0 ]; then
          [ $(tot) -gt $YIELD ] && { echo "$(date +%H:%M:%S) YIELD worker $k at job $j"; exit 0; }
          python3 scripts/v57/count57.py $combo $TARGET > /dev/null
          [ -f $OUT/STOP_$combo ] || bash scripts/v57/q57s.sh $t $roots -- $SET --system $sys --grasp $grasp --out $OUT/$combo
        fi
      fi
      j=$((j + 1))
    done
  done
  all=1; for c in $COMBOS; do [ -f $OUT/STOP_${c%%|*} ] || all=0; done; [ $all -eq 1 ] && break
done
echo "$(date +%H:%M:%S) COLLECT57B_DONE worker $k"
