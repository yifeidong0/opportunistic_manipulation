#!/usr/bin/env bash
# Phase 5.7 fresh confirmation Conf57 (roots 648-671; results/phase_5_7/manifests/splits57.json; DECISIONS H9): every line "tag|mpc56x args" of
# results/phase_5_7/manifests/conf57_arms.txt (written before any Conf57 run) runs ONCE on roots 648-671 x 3 tasks (6 units per arm)
# -> results/phase_5_7/eval/conf57/<task>/<tag>. Resumable (finished trials skipped). Gate: p56_s_/p56_d_/p56_c_/p57_d_/p57_c_ units < MAXU and
# bdex.slice anonymous memory < 11 GB (collection units p57_k_ have their own budget, DECISIONS H8).   bash scripts/v57/confq57.sh  (env MAXU=8)
set -u; cd "$(dirname "$0")/../.."
MAXU=${MAXU:-8}; M=results/phase_5_7/manifests/conf57_arms.txt; F=/sys/fs/cgroup/user.slice/user-1000.slice/user@1000.service/bdex.slice
L() { local n=$1; shift; if systemctl --user is-active --quiet bdex-$n.service; then :; else bash scripts/guard/launch.sh $n "$@" && echo "$(date +%H:%M:%S) launched $n"; fi; }
nrun() { systemctl --user list-units --plain --no-legend "bdex-$1*" | grep -c running; }
anon() { awk '/^anon /{print int($2/1e9)}' $F/memory.stat; }
gate() { while [ $(( $(nrun p56_s_) + $(nrun p56_d_) + $(nrun p56_c_) + $(nrun p57_d_) + $(nrun p57_c_) )) -ge $MAXU ] || [ $(anon) -ge 11 ]; do sleep 15; done; }
[ -f $M ] || { echo "FAILED no $M"; exit 1; }
while IFS= read -r line; do
  [ -z "$line" ] && continue; [[ "$line" == \#* ]] && continue
  tag=${line%%|*}; args=${line#*|}
  for t in reorient reposition repose; do for half in "648,649,650,651,652,653,654,655,656,657,658,659" "660,661,662,663,664,665,666,667,668,669,670,671"; do
    gate; L p57_c_${tag}_${t}_${half%%,*} 5G --env opman -- bash scripts/v56/q56.sh $t $half -- $args --tag $tag --log --out results/phase_5_7/eval/conf57; sleep 5
  done; done
done < <(cat $M)
while [ $(nrun p57_c_) -gt 0 ]; do sleep 60; done
echo "$(date +%H:%M:%S) CONFQ57_DONE"
