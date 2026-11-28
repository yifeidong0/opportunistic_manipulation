#!/usr/bin/env bash
# Phase 5.8 Gate A smoke queue: every line "tag|controller args" of results/phase_5_8/manifests/smoke58_arms.txt runs ONCE on smoke58 (roots
# 696-707 x 3 tasks; 6 units of 6 roots per arm) -> results/phase_5_8/eval/smoke58/<task>/<tag>. Resumable: mpc56x skips finished roots
# (atomic root_XXX.json), units are relaunched only when not running. Re-run the script after appending arms. Gate: p58_s_ units < MAXU and
# bdex.slice anonymous memory < 13 GB.   bash scripts/guard/launch.sh p58_smokeq 1G --env opman -- bash scripts/v58/smokeq58.sh   (env MAXU=14)
set -u; cd "$(dirname "$0")/../.."
MAXU=${MAXU:-14}; M=results/phase_5_8/manifests/smoke58_arms.txt; F=/sys/fs/cgroup/user.slice/user-1000.slice/user@1000.service/bdex.slice; OUT=results/phase_5_8/eval/smoke58
nrun() { systemctl --user list-units --plain --no-legend "bdex-$1*" | grep -c running; }
anon() { awk '/^anon /{print int($2/1e9)}' $F/memory.stat; }
gate() { while [ $(nrun p58_s_) -ge $MAXU ] || [ $(anon) -ge 13 ]; do sleep 15; done; }
done_all() { local t=$1 tag=$2 roots=$3; for r in ${roots//,/ }; do [ -f $OUT/$t/$tag/root_$r.json ] || return 1; done; return 0; }
while IFS= read -r line; do
  [ -z "$line" ] && continue; [[ "$line" == \#* ]] && continue
  tag=${line%%|*}; args=${line#*|}
  for t in reorient reposition repose; do for half in "696,697,698,699,700,701" "702,703,704,705,706,707"; do
    n=p58_s_${tag}_${t}_${half%%,*}; done_all $t $tag $half && continue; systemctl --user is-active --quiet bdex-$n.service && continue
    gate; bash scripts/guard/launch.sh $n 5G --env opman -- bash scripts/v58/q58.sh $t $half -- $args --tag $tag --log --out $OUT && echo "$(date +%H:%M:%S) launched $n"; sleep 4
  done; done
done < <(cat $M)
while [ $(nrun p58_s_) -gt 0 ]; do sleep 60; done
echo "$(date +%H:%M:%S) SMOKEQ58_DONE"
