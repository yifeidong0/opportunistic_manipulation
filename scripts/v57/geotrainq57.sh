#!/usr/bin/env bash
# Phase 5.7 item 6 train-and-evaluate queue (DECISIONS H10, H14). Starts when every combination has STOP_<combo> (15 000 recorded candidates):
#  1. per-combination pools (traingeo57.py build, one unit per combination, ≤ 2 at a time);
#  2. MLP models with the C_all recipe on GPU, sequentially: P_<combo> (one per combination, 15 000 each), J5 (joint, 5 x 15 000), J5g (joint +
#     global geometry vector), and the 5 000-per-combination data level P5k_<combo> / J5_5k (offline only);
#  3. appends the closed-loop lines to results/phase_5_7/manifests/geoeval57b.txt (P_<combo> on its own combination; J5 and J5g on a-e and on the
#     unseen combination f = wood block + Phillips) and launches scripts/v57/geoevalq57b.sh (MAXU=16 once collection has stopped);
#  4. optional DiT joint model (traindit57g.py) after the MLPs; its closed loop needs q57sd.sh (not queued automatically).
# Stateless: every step is skipped when its output exists.   bash scripts/guard/launch.sh p57_geotrainq 1G --env opman -- bash scripts/v57/geotrainq57.sh
set -u; cd "$(dirname "$0")/../.."
D=results/phase_5_7/data/geo; MD=results/phase_5_7/models/geo; M=results/phase_5_7/manifests/geoeval57b.txt; F=/sys/fs/cgroup/user.slice/user-1000.slice/user@1000.service/bdex.slice
COMBOS="a_B2_flat b_B2_knife c_FB_phillips d_OD_marker e_CP_wrench"; ALL=$(echo $COMBOS | tr ' ' ','); E="P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OMP_NUM_THREADS=1 PYTHONPATH=src"
C="--arm wm --pool full --max-decisions 24 --stop-rot 12 --stop-pos 2.4 --kin-check --refine-multi --wm-sel hinge --pool-mult 2"
anon() { awk '/^anon /{print int($2/1e9)}' $F/memory.stat; }
until [ $(ls $D/STOP_* 2>/dev/null | wc -l) -eq 5 ]; do sleep 60; done; [ -f $D/.stop_all ] || touch $D/.stop_all; echo "$(date +%H:%M:%S) all STOP files present"
# pools must be newer than .stop_all (written once when all five STOP files first exist; the STOP files themselves are rewritten by collectq57's monitor)
for c in $COMBOS; do
  [ -f $D/pool_$c.pt ] && [ $D/pool_$c.pt -nt $D/.stop_all ] && continue
  while [ $(anon) -ge 11 ] || [ $(systemctl --user list-units --plain --no-legend 'bdex-p57_gbuild_*' | grep -c running) -ge 2 ]; do sleep 20; done
  bash scripts/guard/launch.sh p57_gbuild_$c 4G --env opman -- env $E python scripts/v57/traingeo57.py build --combos $c --force && echo "$(date +%H:%M:%S) build $c"; sleep 10
done
while [ $(systemctl --user list-units --plain --no-legend 'bdex-p57_gbuild_*' | grep -c running) -gt 0 ]; do sleep 20; done
for c in $COMBOS; do [ -f $D/pool_$c.pt ] && [ $D/pool_$c.pt -nt $D/.stop_all ] || { echo "FAILED pool $c"; exit 1; }; done; echo "$(date +%H:%M:%S) pools built"
T() { local tag=$1; shift; [ -f $MD/$tag/metrics.json ] && return 0; while [ $(anon) -ge 11 ]; do sleep 20; done
      bash scripts/guard/launch.sh p57_gtrain_$tag 8G --env opman --wait -- env $E OMP_NUM_THREADS=6 OPLAY_DEVICE=${TRAIN_DEVICE:-cpu} python scripts/v57/traingeo57.py train --tag $tag "$@"; echo "$(date +%H:%M:%S) trained $tag $([ -f $MD/$tag/metrics.json ] && echo ok || echo FAILED)"; }
for c in $COMBOS; do T P_$c --combos $c --n-per-combo 0; done
T J5 --combos $ALL --n-per-combo 0; T J5g --combos $ALL --n-per-combo 0 --geom
add() { grep -q "^$1|" $M 2>/dev/null || echo "$1|$2|$3" >> $M; }
[ -f $M ] || echo "# Phase 5.7 cross-category closed loop (geotrainq57.sh; DECISIONS H14): Ours 5.6 controller, 24 decisions + stop, roots 200-207 x 3 tasks per combination." > $M
for c in $COMBOS; do [ -f $MD/P_$c/metrics.json ] && add P_$c "$C --model pc57:$MD/P_$c" $c; done
[ -f $MD/J5/metrics.json ] && add J5 "$C --model pc57:$MD/J5" "$ALL,f_B2_phillips"
[ -f $MD/J5g/metrics.json ] && add J5g "$C --model pc57:$MD/J5g" "$ALL,f_B2_phillips"
systemctl --user is-active --quiet bdex-p57_geoevalqb.service || bash scripts/guard/launch.sh p57_geoevalqb 1G --env opman -- env MAXU=16 bash scripts/v57/geoevalq57b.sh; echo "$(date +%H:%M:%S) closed loop queued"
for c in $COMBOS; do T P5k_$c --combos $c --n-per-combo 5000; done; T J5_5k --combos $ALL --n-per-combo 5000
[ -f $MD/DIT_J5/model.pt ] || { while [ $(anon) -ge 11 ]; do sleep 20; done; bash scripts/guard/launch.sh p57_gtrain_DIT_J5 8G --env opman_gpu --wait -- env $E OPLAY_DEVICE=cuda python scripts/v57/traindit57g.py --tag DIT_J5 --combos $ALL --n-per-combo $(python3 -c "import json; print(json.load(open(\"$MD/J5/metrics.json\"))[\"n_per_combo\"])"); echo "$(date +%H:%M:%S) trained DIT_J5 $([ -f $MD/DIT_J5/model.pt ] && echo ok || echo FAILED)"; }
echo "$(date +%H:%M:%S) GEOTRAINQ57_DONE"
