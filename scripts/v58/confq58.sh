#!/usr/bin/env bash
# Phase 5.8 Gate C confirmation queue (EXECUTION_58 Gate C; DECISIONS_58 I13, I20): every line "tag|controller args" of
# results/phase_5_8/manifests/conf58_arms.txt runs ONCE on conf58 (roots 672-695 x 3 tasks = 72 trials; 4 units of 6 roots per task per arm)
# -> results/phase_5_8/eval/conf58/<task>/<tag>. Copy of scripts/v58/smokeq58.sh with the conf58 roots. Resumable: finished roots are skipped
# (atomic root_XXX.json), units relaunched only when not running. Gate: p58_c_ units < MAXU and bdex.slice anonymous memory < 13 GB.
#   bash scripts/guard/launch.sh p58_confq 1G --env opman -- bash scripts/v58/confq58.sh   (env MAXU=16)
set -u; cd "$(dirname "$0")/../.."
MAXU=${MAXU:-16}; M=results/phase_5_8/manifests/conf58_arms.txt; F=/sys/fs/cgroup/user.slice/user-1000.slice/user@1000.service/bdex.slice; OUT=results/phase_5_8/eval/conf58
nrun() { systemctl --user list-units --plain --no-legend "bdex-$1*" | grep -c running; }
anon() { awk '/^anon /{print int($2/1e9)}' $F/memory.stat; }
gate() { while [ $(nrun p58_c_) -ge $MAXU ] || [ $(anon) -ge 13 ]; do sleep 15; done; }
done_all() { local t=$1 tag=$2 roots=$3; for r in ${roots//,/ }; do [ -f $OUT/$t/$tag/root_$r.json ] || return 1; done; return 0; }
while IFS= read -r line; do
  [ -z "$line" ] && continue; [[ "$line" == \#* ]] && continue
  tag=${line%%|*}; args=${line#*|}
  for t in reorient reposition repose; do for q in "672,673,674,675,676,677" "678,679,680,681,682,683" "684,685,686,687,688,689" "690,691,692,693,694,695"; do
    tk=${t:0:5}; [ $t == repose ] && tk=rpose; n=p58_c_${tag}_${tk}_${q%%,*}; done_all $t $tag $q && continue; systemctl --user is-active --quiet bdex-$n.service && continue
    gate; bash scripts/guard/launch.sh $n 5G --env opman -- bash scripts/v58/q58.sh $t $q -- $args --tag $tag --log --out $OUT && echo "$(date +%H:%M:%S) launched $n"; sleep 4
  done; done
done < <(cat $M)
while [ $(nrun p58_c_) -gt 0 ]; do sleep 60; done
echo "$(date +%H:%M:%S) CONFQ58_DONE"
