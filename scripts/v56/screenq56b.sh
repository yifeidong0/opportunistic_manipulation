#!/usr/bin/env bash
# Phase 5.6 Screen56 batch B (DECISIONS G3): measured stop-tolerance factor and its combinations, O4 + stop, two-step simulator search O6; 6 configurations x 3 tasks (8 frozen Dev55 roots each, results/phase_5_6/manifests/splits56.json).
# Learned arms use C_all frozen (results/phase_5_5b/models/ctl/C_all). At most MAXU units of this batch at a time, each launched only while the bdex
# slice holds < SLICE_GB. Resumable: finished trials are skipped (root JSON). -> results/phase_5_6/eval/screen/<task>/<tag>
#   bash scripts/v56/screenq56.sh         (env MAXU=16 SLICE_GB=12)
set -u; cd "$(dirname "$0")/../.."
until grep -q SCREEN_ALL_LAUNCHED results/logs/p56_screenq.log 2>/dev/null; do sleep 30; done      # after batch A has launched all of its units
MAXU=${MAXU:-16}; SLICE_GB=${SLICE_GB:-12}; E=results/phase_5_6/eval/screen
L() { local n=$1; shift; if systemctl --user is-active --quiet bdex-$n.service; then echo "running  $n"; else bash scripts/guard/launch.sh $n "$@" && echo "launched $n"; fi; }
nrun() { systemctl --user list-units --plain --no-legend "bdex-$1*" | grep -c running; }
slice_gb() { echo $(( $(systemctl --user show bdex.slice -p MemoryCurrent --value) / 1000000000 )); }
roots() { python3 -c "import json; print(','.join(map(str, json.load(open('results/phase_5_6/manifests/splits56.json'))['screen56']['$1']['roots'])))"; }
W="--arm wm --pool full --max-decisions 24 --model pc55b:results/phase_5_5b/models/ctl/C_all"; S="--arm sim --pool full --max-decisions 24"
CFG=(
 "L_stop|$W --stop-rot 12 --stop-pos 2.4"
 "L_kin_stop|$W --kin-check --stop-rot 12 --stop-pos 2.4"
 "L_kin_stop_rm_hinge|$W --kin-check --stop-rot 12 --stop-pos 2.4 --refine-multi --wm-sel hinge"
 "L_kin_stop_d48t2|${W/--max-decisions 24/--max-decisions 48} --tick-scale 2 --kin-check --stop-rot 12 --stop-pos 2.4"
 "O4_stop|$S --sel-cost hinge --refine-multi --stop-rot 12 --stop-pos 2.4"
 "O6|${S/--arm sim/--arm sim2} --sel-cost hinge --refine-multi"
)
for c in "${CFG[@]}"; do
  tag=${c%%|*}; args=${c#*|}
  for t in reorient reposition repose; do
    while [ $(nrun p56_s_) -ge $MAXU ] || [ $(slice_gb) -ge $SLICE_GB ]; do sleep 15; done
    L p56_s_${tag}_$t 5G --env opman -- bash scripts/v56/q56.sh $t $(roots $t) -- $args --tag $tag --log --out $E
  done
done
echo "$(date +%H:%M:%S) SCREENB_ALL_LAUNCHED"
while [ $(nrun p56_s_) -gt 0 ]; do sleep 60; done
echo "$(date +%H:%M:%S) SCREEN56B_DONE"
