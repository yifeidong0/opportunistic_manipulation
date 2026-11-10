#!/usr/bin/env bash
# Phase 3.5 W35 training: wmdata symlinks (COMPLETE play sessions only) + GeomWM31 architecture trained from scratch on the rigid-tool play
# (T_GT constant per tick; the tool-relative head's targets are identically zero and are not a prediction claim; freeze_rel=True at inference).
# Matched comparison: W35u (U play), W35g (G play), W35gb (GB play), W35 (U+G+GB pooled), same steps/seed/architecture.
#   scripts/guard/launch.sh p35_train 7G --env opman_gpu -- bash scripts/v35/train35.sh [steps] [arms: U G GB all]
set -euo pipefail
STEPS=${1:-3000}; shift || true; ARMS=${*:-"U G GB all"}
export OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OPLAY_DEVICE=cuda OPLAY_THREADS=4 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True OPLAY_GPU_FRACTION=0.6
python3 - <<'PY'
import json, os
from pathlib import Path
root = Path("results/phase_3_5/play"); n = {}
for arm in ("U", "G", "GB"):
    for idx in sorted(root.glob(f"{arm}/s1/*/index.json")):
        I = json.loads(idx.read_text())
        if I.get("status") != "COMPLETE" and I["ticks"] < 6000:
            continue
        ctx = idx.parent.name; d = Path("results/phase_3_5/wmdata") / arm / I["manifest"]["object_spec"]["name"] / f"{I['manifest']['tool'].replace(':', '_')}__{ctx}"; d.mkdir(parents=True, exist_ok=True)
        if not (d / "ds").exists():
            os.symlink(idx.parent.resolve(), d / "ds")
        n[arm] = n.get(arm, 0) + 1
print("wmdata sessions", n)
PY
W='{"ycb:043_phillips_screwdriver":[0.0,0.3],"ycb:048_hammer":[0.0,0.3],"ycb:033_spatula":[0.0,0.3],"ycb:031_spoon":[0.0,0.3],"ycb:030_fork":[0.0,0.3],"ycb:042_adjustable_wrench":[0.0,0.3]}'
for arm in $ARMS; do
  if [[ $arm == all ]]; then
    python scripts/v31/train31.py --roots results/phase_3_5/wmdata/U results/phase_3_5/wmdata/G results/phase_3_5/wmdata/GB --out results/phase_3_5/models/w35 --steps $STEPS --members 5 --width 512 --working "$W" --seed 0
  elif [[ -d results/phase_3_5/wmdata/$arm ]]; then
    python scripts/v31/train31.py --roots results/phase_3_5/wmdata/$arm --out results/phase_3_5/models/w35_$arm --steps $STEPS --members 5 --width 512 --working "$W" --seed 0
  fi
done
echo TRAIN35_DONE
