#!/usr/bin/env bash
# Copy of vidgeo57.sh for the learned cross-category models (vidgeo57m.py, env-parametrised). Resumable like vidgeo57.sh.
#   bash scripts/guard/launch.sh p57_gv_<tag> 3G --env opman -- bash scripts/v57/vidgeo57m.sh <tag> "<method head>" "<method rest>"
set -euo pipefail; cd "$(dirname "$0")/../.."
export P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=src
export VG_ROOT=results/phase_5_7/eval/geox VG_TAG="$1" VG_HEAD="$2" VG_REST="$3" VG_FLABEL="wood block + Phillips screwdriver (held out from the new data)"
D=results/phase_5_7/videos/geo_$1; S=$D/spec.json; O=results/phase_5_7/videos/geo_$1.mp4; Q=$D/qa; mkdir -p $D
[ -f $S ] || python scripts/v57/vidgeo57m.py spec --out $S
[ -f $Q/check.json ] && python -c "import json,sys; sys.exit(0 if json.load(open('$Q/check.json'))['n_bad']==0 else 1)" || python scripts/v57/vidgeo57m.py check --spec $S --qa $Q
python -c "import json,sys; sys.exit(0 if json.load(open('$Q/check.json'))['n_bad']==0 else 1)" || { echo "FAILED replay check"; exit 1; }
n=$(python -c "import json; print(len(json.load(open('$S'))['slots']))")
for si in $(seq 0 $((n - 1))); do
  [ -f ${O%.mp4}.parts/slot_$(printf %03d $si).mp4 ] || python scripts/v57/vidgeo57m.py grid --spec $S --out $O --only $si
  echo "$(date +%H:%M:%S) VIDGEO_ROUND_DONE $si"
done
python scripts/v57/vidgeo57m.py finish --spec $S --out $O
echo "$(date +%H:%M:%S) VIDGEO_DONE $1"
