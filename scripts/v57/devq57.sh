#!/usr/bin/env bash
# Phase 5.7 Dev55 driver: every line "tag|mpc56x args" of results/phase_5_7/manifests/dev57.txt runs on Dev55 (roots 200-223 x 3 tasks; 6 units
# per arm) -> results/phase_5_7/eval/dev/<task>/<tag>. Stateless, resumable; re-reads the manifest until dev57.closed exists and no unit runs.
#   bash scripts/v57/devq57.sh   (env MAXU=20; gate counts every p56_/p57_ closed-loop unit; slice anonymous memory < 11 GB)
set -u; cd "$(dirname "$0")/../.."
MAXU=${MAXU:-20}; M=results/phase_5_7/manifests/dev57.txt; F=/sys/fs/cgroup/user.slice/user-1000.slice/user@1000.service/bdex.slice
L() { local n=$1; shift; if systemctl --user is-active --quiet bdex-$n.service; then :; else bash scripts/guard/launch.sh $n "$@" && echo "$(date +%H:%M:%S) launched $n"; fi; }
nrun() { systemctl --user list-units --plain --no-legend "bdex-$1*" | grep -c running; }
anon() { awk '/^anon /{print int($2/1e9)}' $F/memory.stat; }
gate() { while [ $(( $(nrun p56_s_) + $(nrun p56_d_) + $(nrun p56_c_) + $(nrun p57_d_) + $(nrun p57_c_) )) -ge $MAXU ] || [ $(anon) -ge 11 ]; do sleep 15; done; }
declare -A SEEN
while true; do
  while IFS= read -r line; do
    [ -z "$line" ] && continue; [[ "$line" == \#* ]] && continue
    tag=${line%%|*}; args=${line#*|}; [ -n "${SEEN[$tag]:-}" ] && continue
    for t in reorient reposition repose; do for half in "200,201,202,203,204,205,206,207,208,209,210,211" "212,213,214,215,216,217,218,219,220,221,222,223"; do
      gate; L p57_d_${tag}_${t}_${half%%,*} 5G --env opman -- bash scripts/v56/q56.sh $t $half -- $args --tag $tag --log --out results/phase_5_7/eval/dev
    done; done
    SEEN[$tag]=1
  done < <(cat $M 2>/dev/null)
  [ -f results/phase_5_7/manifests/dev57.closed ] && [ $(nrun p57_d_) -eq 0 ] && break
  sleep 60
done
echo "$(date +%H:%M:%S) DEVQ57_DONE"
