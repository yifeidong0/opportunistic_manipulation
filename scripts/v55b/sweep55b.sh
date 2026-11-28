#!/usr/bin/env bash
# Phase 5.5b face-change share sweep pipeline (user 15:50: fix the training size at N = 20 000 and vary the face-change share 0-50 %;
# DECISIONS E20). Resumable: every step skips work already on disk.
#   1. Flip-seek collection runs until the training pool holds >= TARGET distinct face changes (scripts/v55b/count55b.py every 10 min) or until
#      the DEADLINE; the stop is recorded in results/phase_5_5b/analysis/collect_stop.json (resume55b.sh relaunches collection only without it).
#   2. Stop collection, final count, build the pooled caches, train the sweep cells on three GPU lanes (then the N = 10 000 grid).
#   3. Closed loop of the five sweep cells: Dev55 (72 trials each; tags S20_f00 ... S20_f50) and the placement panel (48; PL_S20_*), plus
#      PC_face_flip on the panel; at most 16 closed-loop units at a time.
#   4. Tabulate: scripts/v55b/sweeptab55b.py -> results/phase_5_5b/analysis/sweep20k.{json,md}.
#   bash scripts/v55b/sweep55b.sh [TARGET=10500] ["YYYY-MM-DD HH:MM" deadline, default 2026-11-26 23:00]
set -u; cd "$(dirname "$0")/../.."
TARGET=${1:-10500}; DEADLINE=$(date -d "${2:-2026-11-26 23:00}" +%s)
A=results/phase_5_5b/analysis; MG=results/phase_5_5b/models/grid; STOP=$A/collect_stop.json
L() { local n=$1; shift; if systemctl --user is-active --quiet bdex-$n.service; then echo "running  $n"; else bash scripts/guard/launch.sh $n "$@" && echo "launched $n"; fi; }
nrun() { systemctl --user list-units --plain --no-legend "bdex-$1*" | grep -c running; }
pool_face() { python3 -c "import json; print(json.load(open('$A/collect_status.json'))['train_pool']['face'])"; }

if [ ! -f $STOP ]; then
  while true; do
    python3 scripts/v55b/count55b.py > /dev/null || echo "$(date +%H:%M:%S) FAILED count"
    nf=$(pool_face); echo "$(date +%H:%M:%S) pool face changes $nf / $TARGET"
    [ "$nf" -ge "$TARGET" ] && { why=target; break; }
    [ $(date +%s) -ge $DEADLINE ] && { why=deadline; break; }
    sleep 600
  done
  for u in $(systemctl --user list-units --all --plain --no-legend 'bdex-p55b_fs*' 'bdex-p55b_rs_*' 'bdex-p55b_switch1600*' | awk '{print $1}'); do systemctl --user stop "$u"; done
  python3 scripts/v55b/count55b.py > /dev/null; cp $A/collect_status.json $A/collect_status_final.json
  python3 -c "import json, os, time; t='$STOP.tmp'; json.dump(dict(time=time.strftime('%Y-%m-%d %H:%M:%S'), reason='$why', target=$TARGET, train_pool=json.load(open('$A/collect_status_final.json'))['train_pool']), open(t, 'w'), indent=1); os.replace(t, '$STOP')"
  echo "$(date +%H:%M:%S) COLLECTION_STOPPED $why"
fi

[ -f $A/grid_pool.json ] || bash scripts/guard/launch.sh p55b_gridbuild 12G --env opman_gpu --wait -- python scripts/v55b/grid55b.py build
[ -f $A/grid_pool.json ] || { echo "$(date +%H:%M:%S) FAILED build"; exit 1; }
for l in 0 1 2; do L p55b_sweepq$l 6G --env opman_gpu -- bash scripts/v55b/sweepq55b.sh $l; done

CELLS="f50_gnat_n20k f25_gnat_n20k f10_gnat_n20k f03_gnat_n20k f00_gnat_n20k"
while true; do
  n=0; for c in $CELLS; do [ -f $MG/$c/metrics.json ] && n=$((n+1)); done
  [ $n -eq 5 ] && break
  [ $(nrun p55b_sweepq) -eq 0 ] && { echo "$(date +%H:%M:%S) sweep lanes ended with $n / 5 cells"; break; }
  sleep 30
done
echo "$(date +%H:%M:%S) SWEEP_CELLS_DONE"; python3 scripts/v55b/sweeptab55b.py > /dev/null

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
  while [ $(nrun p55b_cl) -ge 16 ]; do sleep 20; done
  L $n $m --env opman -- "$@"
done
while [ $(nrun p55b_cl) -gt 0 ]; do sleep 60; python3 scripts/v55b/sweeptab55b.py > /dev/null; done
python3 scripts/v55b/sweeptab55b.py > /dev/null
echo "$(date +%H:%M:%S) SWEEP55B_DONE"
