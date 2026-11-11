#!/usr/bin/env bash
# Phase 3.6 mosaic from nine single-panel videos (rendered one slot per job by jobs/p36v_<name>.txt), concatenated per panel, stacked 3x3;
# a compare plan (compare.json) is concatenated into compare.mp4 instead. Atomic outputs; existing outputs kept.
#   VD=results/phase_3_6/videos/<name> bash scripts/v36/stack36.sh
set -euo pipefail
cd "$(dirname "$0")/../.."
VD=${VD:?set VD}; E="env OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=2"
if [[ -f $VD/compare.json ]]; then
  [[ -f $VD/compare.mp4 ]] || $E python scripts/v36/video36.py concat --spec $VD/compare.json --out $VD/compare.mp4
  ffmpeg -y -loglevel error -ss 5 -i $VD/compare.mp4 -frames:v 1 -q:v 2 $VD/compare.jpg
  echo "$(date +%H:%M) $VD/compare.mp4"; exit 0
fi
P=()
for st in $(cat $VD/panel_order.txt); do
  pf=$VD/panels/$st; [[ -f $pf.mp4 ]] || $E python scripts/v36/video36.py concat --spec $pf.json --out $pf.mp4; P+=(-i $pf.mp4)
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
