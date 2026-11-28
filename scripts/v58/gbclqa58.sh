#!/usr/bin/env bash
# Phase 5.8 Gate B held-out combination a (wood block + flat screwdriver, B2, 044_flat_screwdriver:g0) on gbcl58 roots 708-719 x 3 tasks, after the
# per-family selection was frozen (DECISIONS_58 I19): B_MLP_G0, B_MLP_G3 (selected), B_DIT_G0 (selected), secondary B_MLP_G2 (offline-gate pass).
# Copy of scripts/v58/gbclq58.sh restricted to these arms. Resumable (finished roots skipped; running units not relaunched).
#   bash scripts/guard/launch.sh p58_gbclqa 1G --env opman -- bash scripts/v58/gbclqa58.sh
set -u; cd "$(dirname "$0")/../.."
MAXU=${MAXU:-14}; F=/sys/fs/cgroup/user.slice/user-1000.slice/user@1000.service/bdex.slice; OUT=results/phase_5_8/eval/gbcl58; MD=results/phase_5_8/models; A=docs/cross_effector_wm_5_7/ASSETS_57.json
CTL="--arm wm --pool full --max-decisions 24 --stop-rot 12 --stop-pos 2.4 --kin-check --refine-multi --wm-sel hinge --pool-mult 2"
combo=a_B2_flat; sys=B2; grasp=044_flat_screwdriver:g0
nrun() { systemctl --user list-units --plain --no-legend "bdex-$1*" | grep -c running; }
anon() { awk '/^anon /{print int($2/1e9)}' $F/memory.stat; }
gate() { while [ $(nrun p58_b_) -ge $MAXU ] || [ $(anon) -ge 13 ]; do sleep 15; done; }
done_all() { for r in ${4//,/ }; do [ -f $OUT/$1/$2/$3/root_$r.json ] || return 1; done; return 0; }
for m in GB_O_MLP_G0 GB_O_MLP_G3 GB_O_DIT_G0 GB_O_MLP_G2; do
  tag=${m/GB_O_/B_}
  for t in reorient reposition repose; do for half in "708,709,710,711,712,713" "714,715,716,717,718,719"; do
    tk=${t:0:5}; [ $t == repose ] && tk=rpose; n=p58_b_${tag}_a_${tk}_${half%%,*}; done_all $combo $t $tag $half && continue; systemctl --user is-active --quiet bdex-$n.service && continue
    gate; bash scripts/guard/launch.sh $n 5G --env opman -- bash scripts/v58/q58s.sh $t $half -- $CTL --model "gb58:$MD/$m|$combo" --tag $tag --log --assets $A --system $sys --grasp $grasp --out $OUT/$combo && echo "$(date +%H:%M:%S) launched $n"; sleep 4
  done; done
done
while [ $(nrun p58_b_) -gt 0 ]; do sleep 60; done
echo "$(date +%H:%M:%S) GBCLQA58_DONE"
