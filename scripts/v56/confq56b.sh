#!/usr/bin/env bash
# Phase 5.6 SECOND fresh confirmation Conf56b (roots 624-647; splits56b.json; DECISIONS G12). Copy of confq56.sh. (PLAN_56 §4; splits56.json conf56): every line "tag|mpc56x args" of results/phase_5_6/manifests/conf56b_arms.txt
# (frozen C_all baseline and ONE selected learned variant, written before the run) runs once on roots 600-623 x 3 tasks (6 units per arm)
# -> results/phase_5_6/eval/conf/<task>/<tag>. Resumable (finished trials skipped).   bash scripts/v56/confq56.sh   (env MAXU=16 SLICE_GB=12)
set -u; cd "$(dirname "$0")/../.."
MAXU=${MAXU:-16}; SLICE_GB=${SLICE_GB:-12}; M=results/phase_5_6/manifests/conf56b_arms.txt
L() { local n=$1; shift; if systemctl --user is-active --quiet bdex-$n.service; then :; else bash scripts/guard/launch.sh $n "$@" && echo "$(date +%H:%M:%S) launched $n"; fi; }
nrun() { systemctl --user list-units --plain --no-legend "bdex-$1*" | grep -c running; }
slice_gb() { echo $(( $(systemctl --user show bdex.slice -p MemoryCurrent --value) / 1000000000 )); }
gate() { while [ $(( $(nrun p56_s_) + $(nrun p56_d_) + $(nrun p56_c_) )) -ge $MAXU ] || [ $(slice_gb) -ge $SLICE_GB ]; do sleep 15; done; }
[ -f $M ] || { echo "FAILED no $M"; exit 1; }
while IFS= read -r line; do
  [ -z "$line" ] && continue; [[ "$line" == \#* ]] && continue
  tag=${line%%|*}; args=${line#*|}
  for t in reorient reposition repose; do for half in "624,625,626,627,628,629,630,631,632,633,634,635" "636,637,638,639,640,641,642,643,644,645,646,647"; do
    gate; L p56_c_b_${tag}_${t}_${half%%,*} 5G --env opman -- bash scripts/v56/q56.sh $t $half -- $args --tag $tag --log --out results/phase_5_6/eval/conf56b
  done; done
done < $M
while [ $(nrun p56_c_b_) -gt 0 ]; do sleep 60; done
echo "$(date +%H:%M:%S) CONFQ56B_DONE"
