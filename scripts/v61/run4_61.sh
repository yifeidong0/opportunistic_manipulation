#!/usr/bin/env bash
# Phase 6.1 four-model comparison on the L1200 snapshot (user request 2026-11-29 07:55): outcome DiT, outcome ensemble MLP, per-step DiT,
# per-step MLP, all with the same PointNet geometry and the same maximum of 80 000 training steps (best validation checkpoint), and the
# privileged-simulator ceiling, on the frozen test set docs/cross_effector_wm_6_1/TEST4_61.json with a 48-decision budget (tick cap x2).
# Resumable: every step skips finished work (model.pt, trial root files).
#   bash scripts/guard/launch.sh p61_run4 1G --env opman -- bash scripts/v61/run4_61.sh
set -u; cd "$(dirname "$0")/../.."; MD=results/phase_6_1/models; log() { echo "$(date +%H:%M:%S) $*"; }
wait_model() { until [ -f "$MD/$1/model.pt" ]; do sleep 120; done; }
route() {  # <tag> <method> [model dir]
  local extra=(); [ -n "${3:-}" ] && extra=(--model "$3")
  bash scripts/guard/launch.sh "p61_wsc4_$1" 1G --env opman --wait -- env PYTHONPATH=src python scripts/v61/wscheck61.py --method "$2" --tag "$1" "${extra[@]}" \
    --trials docs/cross_effector_wm_6_1/TEST4_61.json --decisions 48 --units 4 --collect 25 --restore 25; log "route done $1"; }
gpu_chain() {
  wait_model W4_L1200_o_dit; wait_model W4_L1200_o_mlp                # host memory: start the per-step trainings after both outcome trainings
  # both per-step models train concurrently on the GPU; the second starts after the first has moved its data to the device (host memory freed)
  [ -f "$MD/W4_L1200_l1mlp/model.pt" ] || systemctl --user is-active --quiet bdex-p61_train_W4_l1mlp || bash scripts/guard/launch.sh p61_train_W4_l1mlp 22G --env opman_gpu -- env OPLAY_DEVICE=cuda PYTHONPATH=src python scripts/v61/l161.py train --milestone 1200 --family mlp --tag W4_L1200_l1mlp --steps 80000
  until [ -f "$MD/W4_L1200_l1mlp/model.pt" ] || grep -q '"step"' results/logs/p61_train_W4_l1mlp.log 2>/dev/null; do sleep 60; done
  [ -f "$MD/W4_L1200_l1dit/model.pt" ] || bash scripts/guard/launch.sh p61_train_W4_l1dit 22G --env opman_gpu --wait -- env OPLAY_DEVICE=cuda PYTHONPATH=src python scripts/v61/l161.py train --milestone 1200 --family dit --tag W4_L1200_l1dit --steps 80000
  wait_model W4_L1200_l1mlp; log "trained l1mlp, l1dit"; }
gpu_chain & G=$!
route W4_SIM sim
for m in o_dit o_mlp l1mlp l1dit; do wait_model "W4_L1200_$m"; route "W4_$m" wm "$MD/W4_L1200_$m"; done
wait $G
python3 - <<'EOF'
import json, os
p = "results/phase_6_1/control.json"; c = json.load(open(p)); c["workers"] = 29; json.dump(c, open(p + ".tmp", "w"), indent=1); os.replace(p + ".tmp", p)
EOF
log "RUN4_DONE"
