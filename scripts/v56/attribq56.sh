#!/usr/bin/env bash
# Phase 5.6 failure attribution of the learned controller (PLAN_56 §6): re-run every non-successful Dev55 trial of <tag> with --rank-all
# (selection unchanged; every candidate also simulated -> regret and outcome labels per decision). Deterministic, so trajectories equal the
# original trials (checked by attrib56.py). Starts after D5 collection ends; 8 units outside the evaluation gate.
#   bash scripts/v56/attribq56.sh <tag> -- <the tag's mpc56x args>      -> results/phase_5_6/eval/attrib/<task>/<tag>_ra
set -u; cd "$(dirname "$0")/../.."
tag=$1; shift; [ "${1:-}" == "--" ] && shift
L() { local n=$1; shift; if systemctl --user is-active --quiet bdex-$n.service; then :; else bash scripts/guard/launch.sh $n "$@" && echo "$(date +%H:%M:%S) launched $n"; fi; }
nrun() { systemctl --user list-units --plain --no-legend "bdex-$1*" | grep -c running; }
until grep -q COLLECTQ56_DONE results/logs/p56_collectq.log 2>/dev/null; do sleep 60; done
for t in reorient reposition repose; do
  fails=$(python3 -c "
import json, glob
from pathlib import Path
print(','.join(sorted((Path(f).stem.split('_')[-1] for f in glob.glob('results/phase_5_6/eval/dev/$t/$tag/root_*.json') if Path(f).stem.split('_')[-1].isdigit() and not json.load(open(f))['success']), key=int)))")
  [ -z "$fails" ] && continue
  i=0; for r in ${fails//,/ }; do
    while [ $(nrun p56_k_) -ge 8 ]; do sleep 20; done
    L p56_k_ra_${tag}_${t}_$r 5G --env opman -- bash scripts/v56/q56.sh $t $r -- "$@" --rank-all --tag ${tag}_ra --log --out results/phase_5_6/eval/attrib
  done
done
while [ $(nrun p56_k_ra_) -gt 0 ]; do sleep 60; done
echo "$(date +%H:%M:%S) ATTRIBQ56_DONE $tag"
