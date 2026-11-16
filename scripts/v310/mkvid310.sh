#!/usr/bin/env bash
# Phase 3.10 comparison / mosaic / overview videos from counted records (curated qualitative evidence, never a rate).
#   plan:  bash scripts/v310/mkvid310.sh plan compare <name> <set> <ctrl...> [--grid2]   (4 controllers: --grid2 lays them out 2 x 2)
#          bash scripts/v310/mkvid310.sh plan mosaic  <name> <ctrl> <set...>
#          bash scripts/v310/mkvid310.sh plan overview <name> <ctrl> <set...>
#          -> results/phase_3_10/videos/<name>/plan.json, render specs (scripts/v36/mosaic36.py) and jobs/p36v_<name>.txt rewritten to
#             scripts/v310/video310.py with OMP_NUM_THREADS=1 and OPLAY_OBJ_COLLISION=decomp (render-only replay of logged states).
#   stack: VD=results/phase_3_10/videos/<name> bash scripts/v310/mkvid310.sh stack   (after the render jobs; atomic outputs, existing kept)
set -euo pipefail; cd "$(dirname "$0")/../.."
E="env OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1"
if [[ $1 == plan ]]; then
  kind=$2; name=$3; shift 3; grid2=0; args=()
  for a in "$@"; do [[ $a == --grid2 ]] && grid2=1 || args+=("$a"); done
  python3 scripts/v310/plans310.py "$kind" "$name" "${args[@]}"
  plan=results/phase_3_10/videos/$name/plan.json
  if [[ $grid2 == 1 ]]; then python3 -c "import json,sys; p=json.load(open(sys.argv[1])); p['cols']=2; open(sys.argv[1],'w').write(json.dumps(p,indent=1))" "$plan"; fi
  python3 scripts/v36/mosaic36.py --plan "$plan"
  sed -i -e 's#scripts/v36/video36.py#scripts/v310/video310.py#' -e 's#OMP_NUM_THREADS=2#OMP_NUM_THREADS=1 OPLAY_OBJ_COLLISION=decomp#' "jobs/p36v_$name.txt"
  grep -c . "jobs/p36v_$name.txt"; exit 0
fi
VD=${VD:?set VD}
if [[ -f $VD/compare.json ]]; then
  [[ -f $VD/compare.mp4 ]] || $E python scripts/v310/video310.py concat --spec $VD/compare.json --out $VD/compare.mp4
  ffmpeg -y -loglevel error -ss 5 -i $VD/compare.mp4 -frames:v 1 -q:v 2 $VD/compare.jpg; echo "$(date +%H:%M) $VD/compare.mp4"; exit 0
fi
P=()
for st in $(cat $VD/panel_order.txt); do
  pf=$VD/panels/$st; [[ -f $pf.mp4 ]] || $E python scripts/v310/video310.py concat --spec $pf.json --out $pf.mp4; P+=(-i $pf.mp4)
done
out=$VD/mosaic.mp4
if [[ ! -f $out ]]; then
  # native panel resolution, x264 CRF 20 (artifact standard: no downscaling, CRF <= 23)
  ffmpeg -y -loglevel error "${P[@]}" -filter_complex "[0][1][2]hstack=3[r0];[3][4][5]hstack=3[r1];[6][7][8]hstack=3[r2];[r0][r1][r2]vstack=3" -c:v libx264 -crf 20 -preset medium -pix_fmt yuv420p -r 30 -threads 4 -movflags +faststart $out.tmp.mp4
  mv $out.tmp.mp4 $out
fi
ffmpeg -y -loglevel error -ss 5 -i $out -frames:v 1 -q:v 2 $VD/mosaic.jpg; echo "$(date +%H:%M) $out"
