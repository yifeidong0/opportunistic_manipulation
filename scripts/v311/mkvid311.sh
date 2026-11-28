#!/usr/bin/env bash
# Phase 3.11 comparison / mosaic / overview videos from counted records (curated qualitative evidence, never a rate); as scripts/v310/mkvid310.sh.
#   plan:  bash scripts/v311/mkvid311.sh plan <mosaic|compare|overview> <name> <args of plans311.py ...>
#          -> results/phase_3_11/videos/<name>/plan.json, render specs (scripts/v36/mosaic36.py, cap 600 ticks shown per episode; longer
#             episodes are labelled "cut at tick 600 (record: ...)") and jobs/p36v_<name>.txt rewritten to scripts/v311/video311.py
#             (OMP_NUM_THREADS=1, decomposed collision; render-only replay of logged states).
#   stack: VD=results/phase_3_11/videos/<name> bash scripts/v311/mkvid311.sh stack   (after the render jobs; atomic outputs, existing kept)
set -euo pipefail; cd "$(dirname "$0")/../.."
E="env OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1"
if [[ $1 == plan ]]; then
  kind=$2; name=$3; shift 3
  python3 scripts/v311/plans311.py "$kind" "$name" "$@"
  plan=results/phase_3_11/videos/$name/plan.json
  python3 scripts/v36/mosaic36.py --plan "$plan" --cap ${CAP:-600}
  sed -i -e 's#scripts/v36/video36.py#scripts/v311/video311.py#' -e 's#OMP_NUM_THREADS=2#OMP_NUM_THREADS=1 OPLAY_OBJ_COLLISION=decomp#' -e 's#^p36v_#p311v_#' "jobs/p36v_$name.txt"
  grep -c . "jobs/p36v_$name.txt"; exit 0
fi
VD=${VD:?set VD}
if [[ -f $VD/compare.json ]]; then
  # video36 concat writes atomically and finds the parts next to --out (<out>.parts), so --out is the final name
  [[ -f $VD/compare.mp4 ]] || $E python scripts/v311/video311.py concat --spec $VD/compare.json --out $VD/compare.mp4
  ffmpeg -y -loglevel error -ss 5 -i $VD/compare.mp4 -frames:v 1 -q:v 2 $VD/compare.jpg; echo "$(date +%H:%M) $VD/compare.mp4"; exit 0
fi
P=()
for st in $(cat $VD/panel_order.txt); do
  pf=$VD/panels/$st; [[ -f $pf.mp4 ]] || $E python scripts/v311/video311.py concat --spec $pf.json --out $pf.mp4; P+=(-i $pf.mp4)
done
out=$VD/mosaic.mp4
if [[ ! -f $out ]]; then
  # native panel resolution, x264 CRF 20 (artifact standard: no downscaling, CRF <= 23)
  ffmpeg -y -loglevel error "${P[@]}" -filter_complex "[0][1][2]hstack=3[r0];[3][4][5]hstack=3[r1];[6][7][8]hstack=3[r2];[r0][r1][r2]vstack=3" -c:v libx264 -crf 20 -preset medium -pix_fmt yuv420p -r 30 -threads 2 -movflags +faststart $out.tmp.mp4
  mv $out.tmp.mp4 $out
fi
ffmpeg -y -loglevel error -ss 5 -i $out -frames:v 1 -q:v 2 $VD/mosaic.jpg; echo "$(date +%H:%M) $out"
