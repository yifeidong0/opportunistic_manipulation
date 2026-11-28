#!/usr/bin/env bash
# Phase 5.5b face-change share sweep, closed loop then N = 10 000 grid (DECISIONS E22). Replaces steps 3-4 of scripts/v55b/sweep55b.sh after
# systemd-oomd killed the sweep pipeline and a GPU lane at 22:32 (three GPU grid lanes, ~3.4 GB each, ran next to 16 starting closed-loop units).
# Order now: (1) closed loop of the five sweep cells on Dev55 (tags S20_f??) and the placement panel (PL_S20_f??), plus PC_face_flip on the
# panel, at most MAXCL closed-loop units and each launch only while the bdex slice holds < SLICE_GB; (2) tabulate (sweeptab55b.py ->
# analysis/sweep20k.md); (3) only then the GPU grid lanes (scripts/v55b/sweepq55b.sh; the five N = 20 000 cells are already finished and skipped).
# Resumable: running units are left alone, finished trials and grid cells are skipped from disk.
#   bash scripts/v55b/sweepcl55b.sh            (env MAXCL=16 SLICE_GB=12)
set -u; cd "$(dirname "$0")/../.."
A=results/phase_5_5b/analysis; MG=results/phase_5_5b/models/grid; MAXCL=${MAXCL:-16}; SLICE_GB=${SLICE_GB:-12}
[ -f $A/collect_stop.json ] && [ -f $A/grid_pool.json ] || { echo "$(date +%H:%M:%S) FAILED prerequisites (collect_stop.json / grid_pool.json)"; exit 1; }
L() { local n=$1; shift; if systemctl --user is-active --quiet bdex-$n.service; then echo "running  $n"; else bash scripts/guard/launch.sh $n "$@" && echo "launched $n"; fi; }
nrun() { systemctl --user list-units --plain --no-legend "bdex-$1*" | grep -c running; }
slice_gb() { echo $(( $(systemctl --user show bdex.slice -p MemoryCurrent --value) / 1000000000 )); }

CELLS="f50_gnat_n20k f25_gnat_n20k f10_gnat_n20k f03_gnat_n20k f00_gnat_n20k"
for c in $CELLS; do [ -f $MG/$c/metrics.json ] || echo "$(date +%H:%M:%S) WARNING cell $c not trained; skipped in the closed loop"; done

jobs=()
for c in $CELLS; do
  [ -f $MG/$c/metrics.json ] || continue; tg=S20_${c%%_*}
  for t in reorient reposition repose; do for lo in 200 212; do
    jobs+=("p55b_cl_${tg}_${t}_$lo 5G bash scripts/v55b/q55b.sh $t $lo $((lo+11)) 12 -- --arm wm --pool full --max-decisions 24 --model pc55b:$MG/$c --tag $tg --log --out results/phase_5_5/eval/dev55")
  done; done
done
for c in $CELLS; do
  [ -f $MG/$c/metrics.json ] || continue; tg=S20_${c%%_*}
  for k in 0 1 2; do jobs+=("p55b_clp_${tg}_$k 4G bash scripts/v55b/panelq55b.sh PL_$tg $k 3 -- --arm wm --model pc55b:$MG/$c"); done
done
for k in 0 1 2; do jobs+=("p55b_clp_flip_$k 4G bash scripts/v55b/panelq55b.sh PL_pc_face_flip $k 3 -- --arm wm --model pc55b:results/phase_5_5b/models/pc_face_flip"); done
for j in "${jobs[@]}"; do
  set -- $j; n=$1; m=$2; shift 2
  while [ $(nrun p55b_cl) -ge $MAXCL ] || [ $(slice_gb) -ge $SLICE_GB ]; do sleep 20; done
  L $n $m --env opman -- "$@"
done
echo "$(date +%H:%M:%S) CL_ALL_LAUNCHED"
while [ $(nrun p55b_cl) -gt 0 ]; do sleep 60; python3 scripts/v55b/sweeptab55b.py > /dev/null; done
python3 scripts/v55b/sweeptab55b.py > /dev/null
echo "$(date +%H:%M:%S) SWEEP_CL_DONE"

for l in 0 1 2; do L p55b_sweepq$l 6G --env opman_gpu -- bash scripts/v55b/sweepq55b.sh $l; done
while [ $(nrun p55b_sweepq) -gt 0 ]; do sleep 60; done
echo "$(date +%H:%M:%S) SWEEP55B_DONE"
