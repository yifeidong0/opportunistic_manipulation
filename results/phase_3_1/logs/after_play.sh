#!/usr/bin/env bash
# When the 9 play runs are COMPLETE: build the wmdata view and train W31 from scratch on the GPU (resumable: skips if the model exists).
cd "$(dirname "$0")/../../.."
while systemctl --user list-units 'bdex-p31p*' 'bdex-q31_play*' --no-legend --plain | grep -q "running\|activating"; do sleep 30; done
date; python3 - <<'PY'
import json, os, glob
from pathlib import Path
n = 0
for f in sorted(glob.glob("results/phase_3_1/play/*/*/train/index.json")):
    I = json.load(open(f)); d = Path(f).parent; tool = d.parent.parent.name; obj = d.parent.name
    dst = Path("results/phase_3_1/wmdata") / obj / tool / "ds"; dst.parent.mkdir(parents=True, exist_ok=True)
    if not dst.exists():
        os.symlink(os.path.relpath(d, dst.parent), dst); n += 1
    print(f, I["status"], I["ticks"], "ticks", len(I["scenes"]), "scenes")
print("wmdata links", n)
PY
source ~/miniconda3/etc/profile.d/conda.sh; conda activate opman_gpu; export OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OPLAY_DEVICE=cuda OPLAY_THREADS=4 PYTHONPATH=src PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
W='{"ycb:040_large_marker": [0.0, 0.25], "ycb:031_spoon": [0.0, 0.35], "ycb:042_adjustable_wrench": [0.0, 0.30]}'
if [[ ! -f results/phase_3_1/wm/w31/train_state.json ]] || ! grep -q '"finished": true' results/phase_3_1/wm/w31/train_state.json; then python scripts/v31/train31.py --roots results/phase_3_1/wmdata --out results/phase_3_1/wm/w31 --steps 4000 --members 5 --width 512 --working "$W"; fi
echo "after_play done $(date '+%H:%M')"
