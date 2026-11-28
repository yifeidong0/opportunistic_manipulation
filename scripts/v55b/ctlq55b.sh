#!/usr/bin/env bash
# Phase 5.5b attribution controls (DECISIONS E23; PLAN_55b_DATA amendment 23:00). Resumable: finished models and trials are skipped from disk.
# (1) wait until the N = 10 000 grid lanes (p55b_sweepq*) end; (2) train C_all, C_plan_s1, C_plan_u, S20p_f25 one at a time on the GPU
# (scripts/v55b/ctl55b.py; waits for GPU < 80 C); (3) pick the best grid cell (scripts/v55b/pickgrid55b.py); (4) closed loop of the five arms on
# Dev55 (72) and the placement panel (48) with the E22 memory gate (<= MAXCL closed-loop units, launch only while the bdex slice < SLICE_GB);
# (5) tabulate -> results/phase_5_5b/analysis/ctl55b.{json,md}.     bash scripts/v55b/ctlq55b.sh   (env MAXCL=16 SLICE_GB=12)
set -u; cd "$(dirname "$0")/../.."
A=results/phase_5_5b/analysis; MC=results/phase_5_5b/models/ctl; MG=results/phase_5_5b/models/grid; MAXCL=${MAXCL:-16}; SLICE_GB=${SLICE_GB:-12}
ALL=old,T1flip,edge,refine; PLAN=old,T1flip
L() { local n=$1; shift; if systemctl --user is-active --quiet bdex-$n.service; then echo "running  $n"; else bash scripts/guard/launch.sh $n "$@" && echo "launched $n"; fi; }
nrun() { systemctl --user list-units --plain --no-legend "bdex-$1*" | grep -c running; }
slice_gb() { echo $(( $(systemctl --user show bdex.slice -p MemoryCurrent --value) / 1000000000 )); }
train() {
  local tag=$1; shift; [ -f $MC/$tag/metrics.json ] && { echo "exists   $tag"; return; }
  while [ $(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader) -gt 80 ]; do sleep 20; done
  bash scripts/guard/launch.sh p55b_ctl_$tag 8G --env opman_gpu --wait -- env OPLAY_DEVICE=cuda PYTHONPATH=src python scripts/v55b/ctl55b.py --tag $tag "$@"
  [ -f $MC/$tag/metrics.json ] && echo "$(date +%H:%M:%S) trained $tag" || echo "$(date +%H:%M:%S) FAILED train $tag"
}

while [ $(nrun p55b_sweepq) -gt 0 ]; do sleep 30; done
echo "$(date +%H:%M:%S) GRID_LANES_ENDED"
train C_all --face-src $ALL --rest-src $ALL --n 0 --face-frac 0.25
train C_plan_s1 --face-src $PLAN --rest-src $PLAN --n 0 --face-frac 0.25 --seed 1
train C_plan_u --face-src $PLAN --rest-src $PLAN --n 0 --face-frac -1
train S20p_f25 --face-src $ALL --rest-src $PLAN --n 20000 --f 0.25 --face-frac -1
pick=$(python3 scripts/v55b/pickgrid55b.py) || { echo "$(date +%H:%M:%S) FAILED grid pick"; pick=""; }
echo "$(date +%H:%M:%S) GRID_PICK $pick"

declare -A MODEL=([C_all]=$MC/C_all [C_plan_s1]=$MC/C_plan_s1 [C_plan_u]=$MC/C_plan_u [S20p_f25]=$MC/S20p_f25)
[ -n "$pick" ] && MODEL[G10_$pick]=$MG/$pick
jobs=()
for tg in C_all C_plan_s1 C_plan_u S20p_f25 ${pick:+G10_$pick}; do
  [ -f ${MODEL[$tg]}/metrics.json ] || { echo "$(date +%H:%M:%S) WARNING $tg not trained; skipped"; continue; }
  for t in reorient reposition repose; do for lo in 200 212; do
    jobs+=("p55b_cl_${tg}_${t}_$lo 5G bash scripts/v55b/q55b.sh $t $lo $((lo+11)) 12 -- --arm wm --pool full --max-decisions 24 --model pc55b:${MODEL[$tg]} --tag $tg --log --out results/phase_5_5/eval/dev55")
  done; done
  for k in 0 1 2; do jobs+=("p55b_clp_${tg}_$k 4G bash scripts/v55b/panelq55b.sh PL_$tg $k 3 -- --arm wm --model pc55b:${MODEL[$tg]}"); done
done
for j in "${jobs[@]}"; do
  set -- $j; n=$1; m=$2; shift 2
  while [ $(nrun p55b_cl) -ge $MAXCL ] || [ $(slice_gb) -ge $SLICE_GB ]; do sleep 20; done
  L $n $m --env opman -- "$@"
done
echo "$(date +%H:%M:%S) CL_ALL_LAUNCHED"
while [ $(nrun p55b_cl) -gt 0 ]; do sleep 60; python3 scripts/v55b/ctltab55b.py > /dev/null; done
python3 scripts/v55b/ctltab55b.py > /dev/null; python3 scripts/v55b/sweeptab55b.py > /dev/null
echo "$(date +%H:%M:%S) CTLQ55B_DONE"
