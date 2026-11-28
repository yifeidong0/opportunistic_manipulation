#!/usr/bin/env bash
# geoevalq57d.sh (11:32): copy of geoevalq57b.sh running q57sd.sh (mpc57sd.py: dit57: predictor spec) for the DiT models; units p57_c_d*. Phase 5.7 item 6 (copy of geoevalq57.sh, 08:12): learned closed loop on the combinations a-f for the cross-category models; every unit gets
# env OPLAY_GEOM57 = scripts/v57/geomvec57.py <system> <grasp> (used only by geometry-conditioned checkpoints, ignored otherwise); manifest
# results/phase_5_7/manifests/geoeval57d.txt, units p57_c_d*, closed file geoeval57d.closed.
# Every line "tag|mpc57s args|combos" of results/phase_5_7/manifests/geoeval57d.txt (combos: comma list of combo names, or "all" = a-f) runs on
# roots 200-207 x 3 tasks per combination -> results/phase_5_7/eval/geox/<combo>/<task>/<tag>. Stateless, resumable (finished roots skipped);
# re-reads the manifest until geoeval57d.closed exists. Units are named p57_c_d* so that every evaluation driver's gate counts them; this driver
# launches only while evaluation units (p56_s_/p56_d_/p56_c_/p57_d_/p57_c_) < MAXU and bdex.slice anonymous memory < 11 GB.
#   bash scripts/guard/launch.sh p57_geoevalqd 1G --env opman -- env MAXU=8 bash scripts/v57/geoevalq57.sh
set -u; cd "$(dirname "$0")/../.."
MAXU=${MAXU:-8}; M=results/phase_5_7/manifests/geoeval57d.txt; F=/sys/fs/cgroup/user.slice/user-1000.slice/user@1000.service/bdex.slice
A=docs/cross_effector_wm_5_7/ASSETS_57.json; OUT=results/phase_5_7/eval/geox
declare -A SYS=([a_B2_flat]="B2|044_flat_screwdriver:g0" [b_B2_knife]="B2|032_knife:g0" [c_FB_phillips]="FB|043_phillips_screwdriver:g0" [d_OD_marker]="OD|040_large_marker:g0" [e_CP_wrench]="CP|042_adjustable_wrench:g0" [f_B2_phillips]="B2|043_phillips_screwdriver:g0")
nrun() { systemctl --user list-units --plain --no-legend "bdex-$1*" | grep -c running; }
anon() { awk '/^anon /{print int($2/1e9)}' $F/memory.stat; }
gate() { while [ $(( $(nrun p56_s_) + $(nrun p56_d_) + $(nrun p56_c_) + $(nrun p57_d_) + $(nrun p57_c_) )) -ge $MAXU ] || [ $(anon) -ge 11 ]; do sleep 15; done; }
done_all() { local d=$1; for r in ${2//,/ }; do [ -f $d/root_$(printf %03d $r).json ] || return 1; done; return 0; }
declare -A SEEN
while true; do
  while IFS= read -r line; do
    [ -z "$line" ] && continue; [[ "$line" == \#* ]] && continue
    IFS='|' read -r tag args combos <<< "$line"; [ -n "${SEEN[$tag]:-}" ] && continue
    [ "$combos" == "all" ] && combos="a_B2_flat,b_B2_knife,c_FB_phillips,d_OD_marker,e_CP_wrench,f_B2_phillips"
    for c in ${combos//,/ }; do IFS='|' read -r sys grasp <<< "${SYS[$c]}"
      for t in repose reorient reposition; do for h in "200,201,202,203" "204,205,206,207"; do
        done_all $OUT/$c/$t/$tag $h && continue
        u=p57_c_d${c%%_*}_${tag}_${t}_${h%%,*}; systemctl --user is-active --quiet bdex-$u.service && continue
        gate; bash scripts/guard/launch.sh $u 5G --env opman -- env OPLAY_GEOM57=$(python3 scripts/v57/geomvec57.py $sys $grasp) bash scripts/v57/q57sd.sh $t $h -- $args --tag $tag --log --assets $A --system $sys --grasp $grasp --out $OUT/$c && echo "$(date +%H:%M:%S) launched $u"; sleep 10
      done; done
    done
    SEEN[$tag]=1
  done < <(cat $M 2>/dev/null)
  [ -f results/phase_5_7/manifests/geoeval57d.closed ] && [ $(nrun p57_c_d) -eq 0 ] && break
  sleep 60
done
echo "$(date +%H:%M:%S) GEOEVALQ57D_DONE"
