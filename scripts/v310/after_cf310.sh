#!/usr/bin/env bash
# Phase 3.10 after CF310: fine-tune the macro model (physical loss only; + ranking consistency), offline Gate B on held-out roots, register
# ours310_ft / ours310 and queue their development runs. Resumable: each step is skipped when its output exists.
set -euo pipefail; cd "$(dirname "$0")/../.."
N=$(wc -l < docs/cross_effector_wm_3_10/TRAIN310_ids.txt)
while [ "$(ls results/phase_3_10/data/cf310/*.json 2>/dev/null | wc -l)" -lt "$N" ] && { systemctl --user is-active -q bdex-q310_cf2 || [ "$(systemctl --user list-units 'bdex-p310cf_*' --no-legend | wc -l)" -gt 0 ]; }; do sleep 60; done
echo "$(date +%H:%M) CF310: $(ls results/phase_3_10/data/cf310/*.json | wc -l) / $N roots"
E="env OPLAY_DEVICE=cuda OPLAY_GPU_FRACTION=0.8 OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=2"
for v in ft rank; do
  [ -f results/phase_3_10/models/l2_310_${v}_s0/model.pt ] || scripts/guard/launch.sh p310_l2_${v} 8G --env opman_gpu --wait -- $E python scripts/v310/train310_l2.py train --variant $v --tag 310_${v}_s0 --epochs 30 --seed 0
done
[ -f results/phase_3_10/analysis/gateB310.json ] || scripts/guard/launch.sh p310_gateB 8G --env opman_gpu --wait -- $E python scripts/v310/train310_l2.py eval --models 38b_all_s0 310_ft_s0 310_rank_s0 --out results/phase_3_10/analysis/gateB310.json
python3 - <<'PY'
import json
p = "docs/cross_effector_wm_3_10/CONTROLLERS_310.json"; C = json.load(open(p)); a = C["anchor310"]
for k, tag, d in (("ours310_ft", "310_ft_s0", "anchor310 with the macro model fine-tuned on CF310 (corrected geometry, the planner's own candidate pools), physical loss only (ablation of the ranking loss)."),
                  ("ours310", "310_rank_s0", "anchor310 with the macro model fine-tuned on CF310 with the ranking-consistency loss (predicted settled poses must order same-state candidates like the measured ones).")):
    if k not in C:
        C[k] = dict({x: y for x, y in a.items() if x != "desc"}, l2=tag, l2_root="results/phase_3_10/models", desc=d)
json.dump(C, open(p, "w"), indent=1); print("registered", [k for k in C])
PY
python3 scripts/v310/jobs310.py --set face --ctrls ours310 ours310_ft --chunk 3 > jobs/q310_ours.txt; python3 scripts/v310/jobs310.py --set dev_nonface --ctrls ours310 --chunk 3 >> jobs/q310_ours.txt
echo "$(date +%H:%M) $(wc -l < jobs/q310_ours.txt) ours jobs"
scripts/guard/launch.sh q310_ours 1G -- python scripts/guard/queue.py jobs/q310_ours.txt --parallel 5 --min-free-gb 14
