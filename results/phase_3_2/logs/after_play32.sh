#!/usr/bin/env bash
# Phase 3.2: when every play run is COMPLETE -> wmdata view, tool tables (simulator env), W32 training (GPU env), then the evaluation matrix queue.
# Resumable: training resumes from its checkpoint; the matrix job list skips finished records.
cd "$(dirname "$0")/../../.."
while systemctl --user list-units 'bdex-p32p*' 'bdex-q32_play*' --no-legend --plain | grep -q "running\|activating"; do sleep 30; done
date '+%H:%M play units finished'
source ~/miniconda3/etc/profile.d/conda.sh; conda activate opman
python3 - <<'PY'
import json, os, glob
from pathlib import Path
n = 0; bad = []
for f in sorted(glob.glob("results/phase_3_2/play/*/*/train/index.json")):
    I = json.load(open(f)); d = Path(f).parent; tool = d.parent.parent.name; obj = d.parent.name
    if I.get("status") != "COMPLETE":
        bad.append(str(d))
    dst = Path("results/phase_3_2/wmdata") / obj / tool / "ds"; dst.parent.mkdir(parents=True, exist_ok=True)
    if not dst.exists():
        os.symlink(os.path.relpath(d, dst.parent), dst); n += 1
print("wmdata links", n, "incomplete runs", bad)
PY
W=$(python3 -c "
import json, yaml; B=json.load(open('docs/cross_effector_wm_3_2/GRASP_SPLIT_32.json')); print(json.dumps({t: [0.0, 0.3] for t, v in B['tools'].items() if v['included']}))")
export OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src
python - "$W" <<'PY'
import json, sys
from opportunistic_play.models.wm31 import physical_tool_tables
for t, w in json.loads(sys.argv[1]).items():
    physical_tool_tables(t, working=tuple(w)); print("tables", t)
PY
conda activate opman_gpu; export OPLAY_DEVICE=cuda OPLAY_THREADS=4 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
if [[ ! -f results/phase_3_2/wm/w32/train_state.json ]] || ! grep -q '"finished": true' results/phase_3_2/wm/w32/train_state.json; then python scripts/v31/train31.py --roots results/phase_3_2/wmdata --out results/phase_3_2/wm/w32 --steps 8000 --members 5 --width 512 --working "$W"; fi
date '+%H:%M W32 trained'
conda activate opman; python3 scripts/v32/jobs32.py --ctrl w32
bash scripts/guard/launch.sh q32_eval 1G -- python scripts/guard/queue.py jobs/p32_eval_w32.txt --parallel 18 --global-prefix p32e --min-free-gb 6
date '+%H:%M matrix queue launched'
