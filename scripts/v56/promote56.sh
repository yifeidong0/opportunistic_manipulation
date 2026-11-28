#!/usr/bin/env bash
# Phase 5.6 promotion driver (PLAN_56 §4, §11): every line "tag|mpc56x args" of results/phase_5_6/manifests/promote56.txt runs on Dev55
# (roots 200-223 x 3 tasks; 6 units per arm) -> results/phase_5_6/eval/dev/<task>/<tag>, and on the 48-trial placement panel (3 units) ->
# results/phase_5_6/eval/panel/repose/PL_<tag>. Stateless and resumable (finished trials skipped); re-reads the manifest until
# results/phase_5_6/manifests/promote56.closed exists and every unit has ended.   bash scripts/v56/promote56.sh   (env MAXU=16 SLICE_GB=12)
set -u; cd "$(dirname "$0")/../.."
MAXU=${MAXU:-16}; SLICE_GB=${SLICE_GB:-12}; M=results/phase_5_6/manifests/promote56.txt
L() { local n=$1; shift; if systemctl --user is-active --quiet bdex-$n.service; then :; else bash scripts/guard/launch.sh $n "$@" && echo "$(date +%H:%M:%S) launched $n"; fi; }
nrun() { systemctl --user list-units --plain --no-legend "bdex-$1*" | grep -c running; }
slice_gb() { echo $(( $(systemctl --user show bdex.slice -p MemoryCurrent --value) / 1000000000 )); }
gate() { while [ $(( $(nrun p56_s_) + $(nrun p56_d_) + $(nrun p56_c_) )) -ge $MAXU ] || [ $(slice_gb) -ge $SLICE_GB ]; do sleep 15; done; }
declare -A SEEN
while true; do
  while IFS= read -r line; do
    [ -z "$line" ] && continue; [[ "$line" == \#* ]] && continue
    tag=${line%%|*}; args=${line#*|}; [ -n "${SEEN[$tag]:-}" ] && continue
    for t in reorient reposition repose; do for half in "200,201,202,203,204,205,206,207,208,209,210,211" "212,213,214,215,216,217,218,219,220,221,222,223"; do
      gate; L p56_d_${tag}_${t}_${half%%,*} 5G --env opman -- bash scripts/v56/q56.sh $t $half -- $args --tag $tag --log --out results/phase_5_6/eval/dev
    done; done
    for k in 0 1 2; do gate; L p56_d_PL_${tag}_$k 4G --env opman -- bash scripts/v56/panelq56.sh PL_$tag $k 3 -- $args; done
    SEEN[$tag]=1
  done < <(cat $M 2>/dev/null)
  [ -f results/phase_5_6/manifests/promote56.closed ] && [ $(nrun p56_d_) -eq 0 ] && break
  sleep 60
done
echo "$(date +%H:%M:%S) PROMOTE56_DONE"
