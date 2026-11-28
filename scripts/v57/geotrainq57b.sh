#!/usr/bin/env bash
# Phase 5.7 item 6 (11:16, replaces the sequential training part of geotrainq57.sh after the GPU fault): trains the cross-category MLP models in
# PARALLEL on CPU (one unit per model, one core each), then appends the closed-loop lines and launches geoevalq57b.sh, then the 5 000-per-combination
# models (offline), then the DiT joint model only if CUDA is available. Same models, arguments and outputs as geotrainq57.sh (DECISIONS H14).
#   bash scripts/guard/launch.sh p57_geotrainqb 1G --env opman -- bash scripts/v57/geotrainq57b.sh
set -u; cd "$(dirname "$0")/../.."
D=results/phase_5_7/data/geo; MD=results/phase_5_7/models/geo; M=results/phase_5_7/manifests/geoeval57b.txt; F=/sys/fs/cgroup/user.slice/user-1000.slice/user@1000.service/bdex.slice
COMBOS="a_B2_flat b_B2_knife c_FB_phillips d_OD_marker e_CP_wrench"; ALL=$(echo $COMBOS | tr ' ' ','); E="P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OMP_NUM_THREADS=1 PYTHONPATH=src"
C="--arm wm --pool full --max-decisions 24 --stop-rot 12 --stop-pos 2.4 --kin-check --refine-multi --wm-sel hinge --pool-mult 2"
anon() { awk '/^anon /{print int($2/1e9)}' $F/memory.stat; }
for c in $COMBOS; do [ -f $D/pool_$c.pt ] && [ $D/pool_$c.pt -nt $D/.stop_all ] || { echo "FAILED pool $c"; exit 1; }; done
P() { local tag=$1; shift; [ -f $MD/$tag/metrics.json ] && return 0; systemctl --user is-active --quiet bdex-p57_gtrain_$tag.service && return 0; while [ $(anon) -ge 11 ]; do sleep 20; done
      bash scripts/guard/launch.sh p57_gtrain_$tag 4G --env opman -- env $E OPLAY_DEVICE=cpu python scripts/v57/traingeo57.py train --tag $tag "$@" && echo "$(date +%H:%M:%S) launched training $tag"; sleep 3; }
W() { for tag in "$@"; do while systemctl --user is-active --quiet bdex-p57_gtrain_$tag.service; do sleep 15; done; echo "$(date +%H:%M:%S) $tag $([ -f $MD/$tag/metrics.json ] && echo ok || echo FAILED)"; done; }
for c in $COMBOS; do P P_$c --combos $c --n-per-combo 0; done; P J5 --combos $ALL --n-per-combo 0; P J5g --combos $ALL --n-per-combo 0 --geom
W P_a_B2_flat P_b_B2_knife P_c_FB_phillips P_d_OD_marker P_e_CP_wrench J5 J5g
add() { grep -q "^$1|" $M 2>/dev/null || echo "$1|$2|$3" >> $M; }
[ -f $M ] || echo "# Phase 5.7 cross-category closed loop (geotrainq57b.sh; DECISIONS H14): Ours 5.6 controller, 24 decisions + stop, roots 200-207 x 3 tasks per combination." > $M
for c in $COMBOS; do [ -f $MD/P_$c/metrics.json ] && add P_$c "$C --model pc57:$MD/P_$c" $c; done
[ -f $MD/J5/metrics.json ] && add J5 "$C --model pc57:$MD/J5" "$ALL,f_B2_phillips"
[ -f $MD/J5g/metrics.json ] && add J5g "$C --model pc57:$MD/J5g" "$ALL,f_B2_phillips"
systemctl --user is-active --quiet bdex-p57_geoevalqb.service || bash scripts/guard/launch.sh p57_geoevalqb 1G --env opman -- env MAXU=16 bash scripts/v57/geoevalq57b.sh; echo "$(date +%H:%M:%S) closed loop queued"
for c in $COMBOS; do P P5k_$c --combos $c --n-per-combo 5000; done; P J5_5k --combos $ALL --n-per-combo 5000
W P5k_a_B2_flat P5k_b_B2_knife P5k_c_FB_phillips P5k_d_OD_marker P5k_e_CP_wrench J5_5k
if ~/miniconda3/envs/opman_gpu/bin/python -c "import torch, sys; sys.exit(0 if torch.cuda.is_available() else 1)" 2>/dev/null; then
  [ -f $MD/DIT_J5/model.pt ] || bash scripts/guard/launch.sh p57_gtrain_DIT_J5 8G --env opman_gpu --wait -- env $E OPLAY_DEVICE=cuda python scripts/v57/traindit57g.py --tag DIT_J5 --combos $ALL --n-per-combo $(python3 -c "import json; print(json.load(open(\"$MD/J5/metrics.json\"))[\"n_per_combo\"])")
else echo "$(date +%H:%M:%S) DIT_J5 skipped: CUDA unavailable (GPU fault 10:48, reboot required)"; fi
echo "$(date +%H:%M:%S) GEOTRAINQ57B_DONE"
