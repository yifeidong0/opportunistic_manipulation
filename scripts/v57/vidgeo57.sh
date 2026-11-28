#!/usr/bin/env bash
# Phase 5.7 item 4 qualitative overview (privileged planner on the other tool-object combinations), scripts/v57/vidgeo57.py.
# Resumable after a kill / power loss: the spec, check report, per-panel segments (<out>.panels/<combo>/slot_XXX.mp4) and stacked rounds
# (<out>.parts/slot_XXX.mp4) are written atomically and reused when complete; rerunning the same command rebuilds only what is missing.
# One python process at a time (rounds rendered sequentially, one simulator scene open at a time).
#   bash scripts/guard/launch.sh p57_gv_render 3G --env opman -- bash scripts/v57/vidgeo57.sh
set -euo pipefail; cd "$(dirname "$0")/../.."
export P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=src
S=results/phase_5_7/videos/geo/spec_geo.json; O=results/phase_5_7/videos/geo_overview.mp4; Q=results/phase_5_7/videos/geo/qa
[ -f $S ] || python scripts/v57/vidgeo57.py spec --out $S
[ -f $Q/check.json ] && python -c "import json,sys; sys.exit(0 if json.load(open('$Q/check.json'))['n_bad']==0 else 1)" || python scripts/v57/vidgeo57.py check --spec $S --qa $Q
n=$(python -c "import json; print(len(json.load(open('$S'))['slots']))")
for si in $(seq 0 $((n - 1))); do
  [ -f ${O%.mp4}.parts/slot_$(printf %03d $si).mp4 ] || python scripts/v57/vidgeo57.py grid --spec $S --out $O --only $si
  echo "$(date +%H:%M:%S) VIDGEO_ROUND_DONE $si"
done
python scripts/v57/vidgeo57.py finish --spec $S --out $O
echo "$(date +%H:%M:%S) VIDGEO_DONE"
