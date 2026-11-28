#!/usr/bin/env bash
# Phase 5.7 item 4 full privileged evaluation on other tool-object systems (coordinator 2026-11-27): 6 combinations x roots 200-207 x 3 tasks
# (144 trials), privileged planner with the Ours 5.6 settings, -> results/phase_5_7/eval/geo/<combo>/<task>/O_geo. f_B2_phillips is the matched
# block reference (B2 = ASSETS_5 block, Phillips screwdriver g0).
# Stateless and resumable: a worker (q57s.sh, 4 roots) is launched only if one of its root_XXX.json is missing and its unit is not running;
# mpc57s skips finished roots. Gate before every launch: fewer than MAXU running p57_geo_* units (this driver included) and bdex.slice anonymous
# memory < 11 GB; launches >= 10 s apart; a worker is retried at most 3 times per driver lifetime.
#   relaunch (after power loss / dead driver): bash scripts/guard/launch.sh p57_geo_fullq 1G --env opman -- bash scripts/v57/geofullq57.sh
#   table: bash scripts/guard/launch.sh p57_geo_tab 3G --env opman --wait -- python scripts/v57/geotab57.py
set -u; cd "$(dirname "$0")/../.."
MAXU=${MAXU:-8}; F=/sys/fs/cgroup/user.slice/user-1000.slice/user@1000.service/bdex.slice; A=docs/cross_effector_wm_5_7/ASSETS_57.json; OUT=results/phase_5_7/eval/geo
SET="--arm sim --pool full --max-decisions 24 --kin-check --refine-multi --sel-cost hinge --pool-mult 2 --stop-rot 12 --stop-pos 2.4 --log --tag O_geo --assets $A"
COMBOS="a_B2_flat|B2|044_flat_screwdriver:g0 b_B2_knife|B2|032_knife:g0 c_FB_phillips|FB|043_phillips_screwdriver:g0 d_OD_marker|OD|040_large_marker:g0 e_CP_wrench|CP|042_adjustable_wrench:g0 f_B2_phillips|B2|043_phillips_screwdriver:g0"
HALVES="200,201,202,203 204,205,206,207"
nrun() { systemctl --user list-units --plain --no-legend 'bdex-p57_geo_*' | grep -c running; }
anon() { awk '/^anon /{print int($2/1e9)}' $F/memory.stat; }
done_all() { local d=$1; for r in ${2//,/ }; do [ -f $d/root_$(printf %03d $r).json ] || return 1; done; return 0; }
declare -A TRIES
while true; do
  live=0
  for c in $COMBOS; do
    IFS='|' read -r combo sys grasp <<< "$c"
    for t in repose reorient reposition; do for h in $HALVES; do
      case $t in reorient) ts=reor ;; repose) ts=repo ;; reposition) ts=rpos ;; esac
      u=p57_geo_${combo%%_*}_${ts}_${h%%,*}
      done_all $OUT/$combo/$t/O_geo $h && continue
      if systemctl --user is-active --quiet bdex-$u.service; then live=$((live+1)); continue; fi
      n=${TRIES[$u]:-0}; [ $n -ge 3 ] && continue
      live=$((live+1))
      while [ $(nrun) -ge $MAXU ] || [ $(anon) -ge 11 ]; do sleep 15; done
      bash scripts/guard/launch.sh $u 5G --env opman -- bash scripts/v57/q57s.sh $t $h -- $SET --system $sys --grasp $grasp --out $OUT/$combo && echo "$(date +%H:%M:%S) launched $u (try $((n+1)))"
      TRIES[$u]=$((n+1)); sleep 10
    done; done
  done
  [ $live -eq 0 ] && break
  sleep 30
done
echo "$(date +%H:%M:%S) GEOFULLQ57_DONE (workers that failed 3 times are left incomplete; see the launch lines above)"
