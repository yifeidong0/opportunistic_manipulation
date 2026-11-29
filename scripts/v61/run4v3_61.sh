#!/usr/bin/env bash
# Phase 6.1 four-model comparison with the v3 candidate generator (D28, --contact3) at control time: the same models, test set (TEST4_61.json),
# budget (48 decisions) and ceiling as run4_61.sh, which used the v2 generator. Starts after run4_61.sh has finished. Resumable.
#   bash scripts/guard/launch.sh p61_run4v3 1G --env opman -- bash scripts/v61/run4v3_61.sh
set -u; cd "$(dirname "$0")/../.."; MD=results/phase_6_1/models; log() { echo "$(date +%H:%M:%S) $*"; }
while systemctl --user is-active --quiet bdex-p61_run4; do sleep 300; done
route() {  # <tag> <method> [model dir]
  local extra=(); [ -n "${3:-}" ] && extra=(--model "$3")
  bash scripts/guard/launch.sh "p61_wsc4v3_$1" 1G --env opman --wait -- env PYTHONPATH=src python scripts/v61/wscheck61.py --method "$2" --tag "$1" "${extra[@]}" \
    --trials docs/cross_effector_wm_6_1/TEST4_61.json --decisions 48 --contact3 --units 4 --collect 25 --restore 25; log "route done $1"; }
route W4v3_SIM sim
for m in o_dit o_mlp l1mlp l1dit; do until [ -f "$MD/W4_L1200_$m/model.pt" ]; do sleep 120; done; route "W4v3_$m" wm "$MD/W4_L1200_$m"; done
python3 - <<'PY'
import json, os
p = "results/phase_6_1/control.json"; c = json.load(open(p)); c["workers"] = 29; json.dump(c, open(p + ".tmp", "w"), indent=1); os.replace(p + ".tmp", p)
PY
log "RUN4V3_DONE"
