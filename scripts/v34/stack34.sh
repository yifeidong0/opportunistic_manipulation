#!/usr/bin/env bash
# Phase 3.4 mosaic from nine single-panel videos (rendered one slot per job by jobs/p34v_<name>.txt), concatenated per panel, stacked 3x3.
#   VD=results/phase_3_4/videos/<name> bash scripts/v34/stack34.sh   (atomic outputs; existing outputs kept)
set -euo pipefail
cd "$(dirname "$0")/../.."
VD=${VD:?set VD}; E="env OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=2"; P=()
for st in $(cat $VD/panel_order.txt); do
  pf=$VD/panels/$st; [[ -f $pf.mp4 ]] || $E python scripts/v34/video34.py concat --spec $pf.json --out $pf.mp4; P+=(-i $pf.mp4)
done
out=$VD/mosaic_crf20.mp4
if [[ ! -f $out ]]; then
  ffmpeg -y -loglevel error "${P[@]}" -filter_complex "[0][1][2]hstack=3[r0];[3][4][5]hstack=3[r1];[6][7][8]hstack=3[r2];[r0][r1][r2]vstack=3" -c:v libx264 -crf 20 -preset medium -pix_fmt yuv420p -r 30 -threads 6 $out.tmp.mp4
  mv $out.tmp.mp4 $out
fi
if [[ ! -f $VD/mosaic.mp4 ]]; then
  ffmpeg -y -loglevel error -i $out -c:v libx264 -crf 23 -preset medium -pix_fmt yuv420p -threads 6 $VD/mosaic.tmp.mp4 && mv $VD/mosaic.tmp.mp4 $VD/mosaic.mp4
fi
ffmpeg -y -loglevel error -ss 5 -i $VD/mosaic.mp4 -frames:v 1 -q:v 2 $VD/mosaic.jpg
echo "$(date +%H:%M) $VD/mosaic.mp4"
