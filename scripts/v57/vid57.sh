#!/usr/bin/env bash
# Phase 5.7 qualitative videos (data composition + world-model prediction accuracy). Resumable: replays are cached per candidate under
# <out>/cache, rendered panel segments under <video>.parts; rerunning a step skips finished work. One unit at a time; renders capped at 3G.
#   bash scripts/v57/vid57.sh data   # select + render results/phase_5_7/videos/data_composition.mp4
#   bash scripts/v57/vid57.sh wm     # select + render results/phase_5_7/videos/wm_accuracy.mp4
set -euo pipefail; cd "$(dirname "$0")/../.."
which="${1:?data|wm}"
ENVV=(env P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OMP_NUM_THREADS=1 PYTHONPATH=src)
V=results/phase_5_7/videos
if [[ "$which" == data ]]; then
  bash scripts/guard/launch.sh p57_vid_datasel 5G --env opman --wait -- "${ENVV[@]}" python scripts/v57/datavid57.py select --out $V/data --rounds 3 --max-tries 40
  bash scripts/guard/launch.sh p57_vid_datarender 3G --env opman --wait -- "${ENVV[@]}" python scripts/v57/datavid57.py grid --spec $V/data/spec_data.json --out $V/data_composition.mp4
else
  bash scripts/guard/launch.sh p57_vid_wmsel 5G --env opman --wait -- "${ENVV[@]}" python scripts/v57/wmvid57.py select --out $V/wm
  bash scripts/guard/launch.sh p57_vid_wmrender 3G --env opman --wait -- "${ENVV[@]}" python scripts/v57/wmvid57.py grid --spec $V/wm/spec_wm.json --out $V/wm_accuracy.mp4
fi
