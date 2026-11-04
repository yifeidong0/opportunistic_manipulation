#!/usr/bin/env bash
# Post-hoc development runs after the locked evaluation (labelled post hoc, never official): ours with a 400-tick budget (time-budget sensitivity,
# reported separately as the instruction requires) and ours with 48 proposals (coverage). Waits for the official run, then queues.
cd "$(dirname "$0")/../.."; source $HOME/miniconda3/etc/profile.d/conda.sh; conda activate opman
until [ $(ls results/oplay210/eval/ours/official | wc -l) -ge 1440 ] && [ $(ls results/oplay210/eval/base29/official | wc -l) -ge 1440 ]; do sleep 120; done
python - <<'PY'
import json
p = "docs/cross_effector_wm_2_10/CONTROLLERS.json"; C = json.load(open(p))
if "ours_k48" not in C:
    d = json.loads(json.dumps(C["ours"])); d["planner"].update(candidates=48, kin_extra=24); d["desc"] = "POST HOC: frozen controller with 48 scored proposals"; C["ours_k48"] = d; open(p, "w").write(json.dumps(C, indent=1))
PY
python scripts/v210/jobs.py --ctrl ours --manifest dev --name ph400 --snap frozen --interleave --max-actions 400
python scripts/v210/jobs.py --ctrl ours ours_k48 --manifest dev --name phk48 --snap frozen --interleave
cat jobs/p210_phk48.txt >> jobs/p210_ph400.txt
exec python scripts/guard/queue.py jobs/p210_ph400.txt --parallel 16 --global-prefix p210 --min-free-gb 6
