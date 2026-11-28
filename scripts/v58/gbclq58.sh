#!/usr/bin/env bash
# Phase 5.8 Gate B closed loop, in-domain combinations c / d / e on gbcl58 (roots 708-719 x 3 tasks; splits58.json; DECISIONS_58 I16): outcome MLP
# and DiT at G0-G3, Ours 5.6 controller unchanged. Each arm starts when its model exists -> results/phase_5_8/eval/gbcl58/<combo>/<task>/<tag>.
# Resumable (finished roots skipped; running units not relaunched). Unit names: reori / repos / rpose (21:58 fix: 'repose' and 'reposition'
# both truncated to 'repos', so the repose units were skipped as already running). Gate: p58_b_ units < MAXU, bdex.slice anonymous memory < 13 GB.
#   bash scripts/guard/launch.sh p58_gbclq 1G --env opman -- bash scripts/v58/gbclq58.sh   (env MAXU=14; COMBOS to override)
set -u; cd "$(dirname "$0")/../.."
MAXU=${MAXU:-14}; F=/sys/fs/cgroup/user.slice/user-1000.slice/user@1000.service/bdex.slice; OUT=results/phase_5_8/eval/gbcl58; MD=results/phase_5_8/models; A=docs/cross_effector_wm_5_7/ASSETS_57.json
CTL="--arm wm --pool full --max-decisions 24 --stop-rot 12 --stop-pos 2.4 --kin-check --refine-multi --wm-sel hinge --pool-mult 2"
COMBOS=${COMBOS:-"c_FB_phillips|FB|043_phillips_screwdriver:g0 d_OD_marker|OD|040_large_marker:g0 e_CP_wrench|CP|042_adjustable_wrench:g0"}
nrun() { systemctl --user list-units --plain --no-legend "bdex-$1*" | grep -c running; }
anon() { awk '/^anon /{print int($2/1e9)}' $F/memory.stat; }
gate() { while [ $(nrun p58_b_) -ge $MAXU ] || [ $(anon) -ge 13 ]; do sleep 15; done; }
done_all() { for r in ${4//,/ }; do [ -f $OUT/$1/$2/$3/root_$r.json ] || return 1; done; return 0; }
for fam in MLP DIT; do for l in 0 1 2 3; do
  m=GB_O_${fam}_G$l; tag=B_${fam}_G$l; while [ ! -f $MD/$m/model.pt ]; do sleep 30; done
  for cs in $COMBOS; do IFS='|' read -r combo sys grasp <<< "$cs"
    for t in reorient reposition repose; do for half in "708,709,710,711,712,713" "714,715,716,717,718,719"; do
      tk=${t:0:5}; [ $t == repose ] && tk=rpose; n=p58_b_${tag}_${combo%%_*}_${tk}_${half%%,*}; done_all $combo $t $tag $half && continue; systemctl --user is-active --quiet bdex-$n.service && continue
      gate; bash scripts/guard/launch.sh $n 5G --env opman -- bash scripts/v58/q58s.sh $t $half -- $CTL --model "gb58:$MD/$m|$combo" --tag $tag --log --assets $A --system $sys --grasp $grasp --out $OUT/$combo && echo "$(date +%H:%M:%S) launched $n"; sleep 4
    done; done
  done
done; done
while [ $(nrun p58_b_) -gt 0 ]; do sleep 60; done
echo "$(date +%H:%M:%S) GBCLQ58_DONE"
