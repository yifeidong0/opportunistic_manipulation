#!/usr/bin/env bash
# Launches the main physical-vs-frozen matrix (216 jobs, both attachments) as soon as W31 is trained; then the frozen-relative control on the aux quarter.
cd "$(dirname "$0")/../../.."
while ! grep -q '"finished": true' results/phase_3_1/wm/w31/train_state.json 2>/dev/null || [[ ! -f results/phase_3_1/wm/w31/metrics.json ]]; do sleep 30; done
date '+%H:%M W31 trained'
bash scripts/guard/launch.sh q31_eval 1G -- python scripts/guard/queue.py jobs/p31_eval_w31.txt --parallel 14 --global-prefix p31e --min-free-gb 8
sleep 120
bash scripts/guard/launch.sh q31_frel 1G -- python scripts/guard/queue.py jobs/p31_eval_w31_frozenrel_aux.txt --parallel 16 --global-prefix p31e --min-free-gb 8
date '+%H:%M queues launched'
