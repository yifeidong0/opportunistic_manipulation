#!/usr/bin/env bash
# Phase 3.6 W36 training: wmdata symlinks (COMPLETE play sessions only) + GeomWM31 architecture trained from scratch on the rigid-tool play
# (T_GT constant per tick; the tool-relative head's targets are identically zero and are not a prediction claim; freeze_rel=True at inference).
# Matched comparison: W36-U (uniform low-fixture play) vs W36-G (graph-guided low-fixture play) vs W36-GR (§13 global graph-indexed reset play,
# arm GR, added 2026-11-11 22:15; identical architecture / steps / seed; 'all' = pooled U+G only).
#   scripts/guard/launch.sh p36_train 7G --env opman_gpu -- bash scripts/v36/train36.sh [steps] [arms: U G all]
set -euo pipefail
STEPS=${1:-3000}; shift || true; ARMS=${*:-"U G GB all"}
export OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OPLAY_DEVICE=cuda OPLAY_THREADS=4 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True OPLAY_GPU_FRACTION=${OPLAY_GPU_FRACTION:-0.6}
python3 - <<'PY'
import json, os
from pathlib import Path
root = Path("results/phase_3_6/play"); n = {}
for arm in ("U", "G", "GR"):
    for idx in sorted(root.glob(f"{arm}/s1/*/index.json")):
        I = json.loads(idx.read_text())
        if I.get("status") != "COMPLETE" and I["ticks"] < 6000:
            continue
        ctx = idx.parent.name; d = Path("results/phase_3_6/wmdata") / arm / I["manifest"]["object_spec"]["name"] / f"{I['manifest']['tool'].replace(':', '_')}__{ctx}"; d.mkdir(parents=True, exist_ok=True)
        if not (d / "ds").exists():
            os.symlink(idx.parent.resolve(), d / "ds")
        n[arm] = n.get(arm, 0) + 1
print("wmdata sessions", n)
PY
W='{"ycb:006_mustard_bottle": [0.0, 0.3], "ycb:011_banana": [0.0, 0.3], "ycb:038_padlock": [0.0, 0.3], "ycb:013_apple": [0.0, 0.3], "ycb:031_spoon": [0.0, 0.3], "ycb:072-c_toy_airplane": [0.0, 0.3], "ycb:016_pear": [0.0, 0.3], "ycb:025_mug": [0.0, 0.3], "ycb:048_hammer": [0.0, 0.3], "ycb:009_gelatin_box": [0.0, 0.3], "ycb:035_power_drill": [0.0, 0.3], "ycb:054_softball": [0.0, 0.3], "ycb:021_bleach_cleanser": [0.0, 0.3], "ycb:010_potted_meat_can": [0.0, 0.3], "ycb:065-a_cups": [0.0, 0.3], "ycb:005_tomato_soup_can": [0.0, 0.3], "ycb:004_sugar_box": [0.0, 0.3], "ycb:033_spatula": [0.0, 0.3], "ycb:026_sponge": [0.0, 0.3], "ycb:073-b_lego_duplo": [0.0, 0.3], "ycb:052_extra_large_clamp": [0.0, 0.3], "ycb:057_racquetball": [0.0, 0.3], "ycb:024_bowl": [0.0, 0.3], "ycb:012_strawberry": [0.0, 0.3]}'
for arm in $ARMS; do
  if [[ $arm == all ]]; then
    python scripts/v31/train31.py --roots results/phase_3_6/wmdata/U results/phase_3_6/wmdata/G --out results/phase_3_6/models/w36 --steps $STEPS --members 5 --width 512 --working "$W" --seed 0
  elif [[ -d results/phase_3_6/wmdata/$arm ]]; then
    python scripts/v31/train31.py --roots results/phase_3_6/wmdata/$arm --out results/phase_3_6/models/w36_$arm --steps $STEPS --members 5 --width 512 --working "$W" --seed 0
  fi
done
echo TRAIN36_DONE
