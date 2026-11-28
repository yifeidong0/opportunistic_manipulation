#!/usr/bin/env bash
# Phase 5.6 D5 collection launcher + monitor: 5 on-policy workers (L_all controller, --rank-all --record) and 3 teacher-control workers (T1),
# until each source has >= 6 000 labelled candidates (scripts/v56/collectmon56.py writes data/<kind>/STOP). Resumable.  bash scripts/v56/collectq56.sh
set -u; cd "$(dirname "$0")/../.."
L() { local n=$1; shift; if systemctl --user is-active --quiet bdex-$n.service; then :; else bash scripts/guard/launch.sh $n "$@" && echo "$(date +%H:%M:%S) launched $n"; fi; }
nrun() { systemctl --user list-units --plain --no-legend "bdex-$1*" | grep -c running; }
LALL="--arm wm --pool full --max-decisions 48 --tick-scale 2 --kin-check --refine-multi --wm-sel hinge --pool-mult 2 --model pc55b:results/phase_5_5b/models/ctl/C_all"
T1="--arm sim --pool full --max-decisions 24 --sel-cost hinge --refine-multi"
[ -f results/phase_5_6/data/onpol/STOP ] || for k in 0 1 2 3 4; do L p56_k_onpol_$k 5G --env opman -- env NR=40 bash scripts/v56/collect56.sh onpol Onpol_Lall $k 5 -- $LALL; done
[ -f results/phase_5_6/data/teach/STOP ] || for k in 0 1 2; do L p56_k_teach_$k 5G --env opman -- env NR=120 bash scripts/v56/collect56.sh teach Teach_T1 $k 3 -- $T1; done
while [ $(nrun p56_k_) -gt 0 ]; do python3 scripts/v56/collectmon56.py > /dev/null; sleep 120; done
python3 scripts/v56/collectmon56.py > /dev/null; echo "$(date +%H:%M:%S) COLLECTQ56_DONE"
