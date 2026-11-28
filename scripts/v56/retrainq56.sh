#!/usr/bin/env bash
# Phase 5.6 D5 retraining + screen (DECISIONS D5a): after collection ends (COLLECTQ56_DONE), train the C_all recipe on base + on-policy increment
# (D5_onpol) and on base + equal-budget teacher increment (D5_teach) with rebuilt increment caches, then run both models under the L_all
# controller on Screen56 (tags L_all_D5on, L_all_D5te). Resumable (finished models / trials skipped).   bash scripts/v56/retrainq56.sh
set -u; cd "$(dirname "$0")/../.."
L() { local n=$1; shift; if systemctl --user is-active --quiet bdex-$n.service; then :; else bash scripts/guard/launch.sh $n "$@" && echo "$(date +%H:%M:%S) launched $n"; fi; }
nrun() { systemctl --user list-units --plain --no-legend "bdex-$1*" | grep -c running; }
slice_gb() { echo $(( $(systemctl --user show bdex.slice -p MemoryCurrent --value) / 1000000000 )); }
gate() { while [ $(( $(nrun p56_s_) + $(nrun p56_d_) + $(nrun p56_c_) )) -ge ${MAXU:-20} ] || [ $(slice_gb) -ge 12 ]; do sleep 15; done; }
roots() { python3 -c "import json; print(','.join(map(str, json.load(open('results/phase_5_6/manifests/splits56.json'))['screen56']['$1']['roots'])))"; }
until grep -q COLLECTQ56_DONE results/logs/p56_collectq.log 2>/dev/null; do sleep 60; done
for spec in "D5_onpol onpol" "D5_teach teach"; do
  set -- $spec; [ -f results/phase_5_6/models/$1/metrics.json ] && continue
  while [ $(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader) -gt 80 ]; do sleep 20; done
  while [ $(slice_gb) -ge 11 ]; do sleep 20; done
  bash scripts/guard/launch.sh p56_train_$1 8G --env opman_gpu --wait -- env OPLAY_DEVICE=cuda PYTHONPATH=src python scripts/v56/train56x.py --tag $1 --extra $2 --rebuild
  [ -f results/phase_5_6/models/$1/metrics.json ] && echo "$(date +%H:%M:%S) trained $1" || echo "$(date +%H:%M:%S) FAILED train $1"
done
LALL="--arm wm --pool full --max-decisions 48 --tick-scale 2 --kin-check --refine-multi --wm-sel hinge --pool-mult 2"
for spec in "L_all_D5on D5_onpol" "L_all_D5te D5_teach"; do
  set -- $spec; [ -f results/phase_5_6/models/$2/metrics.json ] || continue
  for t in reorient reposition repose; do gate; L p56_s_${1}_$t 5G --env opman -- bash scripts/v56/q56.sh $t $(roots $t) -- $LALL --model pc55b:results/phase_5_6/models/$2 --tag $1 --log --out results/phase_5_6/eval/screen; done
done
while [ $(nrun p56_s_L_all_D5) -gt 0 ]; do sleep 60; done
echo "$(date +%H:%M:%S) RETRAINQ56_DONE"
