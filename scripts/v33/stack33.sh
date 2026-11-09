#!/usr/bin/env bash
# Phase 3.3 mosaic from the nine panel videos (3x3: rows reorientation / reposition / repose, columns 0-2 as in mosaic33.py).
# Panels are rendered one slot per job (~0.7 GB each; a 3x3 slot job would spawn nine simulators, see machine-memory-limits), then concatenated and stacked.
#   bash scripts/v33/stack33.sh   (after every panel slot exists; atomic outputs)
set -euo pipefail
cd "$(dirname "$0")/../.."
VD=${VD:-results/phase_3_3/videos}; E="env OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=2"
P=()
if [[ -f $VD/panel_order.txt ]]; then STEMS=$(cat $VD/panel_order.txt); else STEMS=$(for fam in reorientation reposition repose; do for c in 0 1 2; do echo panel_${fam}_${c}; done; done); fi
for st in $STEMS; do
  pf=$VD/panels/$st; [[ -f $pf.mp4 ]] || $E python scripts/v33/video33.py concat --spec $pf.json --out $pf.mp4; P+=(-i $pf.mp4)
done
out=$VD/mosaic_crf20.mp4
if [[ ! -f $out ]]; then
  ffmpeg -y -loglevel error "${P[@]}" -filter_complex "[0][1][2]hstack=3[r0];[3][4][5]hstack=3[r1];[6][7][8]hstack=3[r2];[r0][r1][r2]vstack=3" -c:v libx264 -crf 20 -preset medium -pix_fmt yuv420p -r 30 -threads 8 $out.tmp.mp4
  mv $out.tmp.mp4 $out
fi
if [[ ! -f $VD/mosaic.mp4 ]]; then
  ffmpeg -y -loglevel error -i $out -c:v libx264 -crf 23 -preset medium -pix_fmt yuv420p -threads 8 $VD/mosaic.tmp.mp4 && mv $VD/mosaic.tmp.mp4 $VD/mosaic.mp4
fi
ffmpeg -y -loglevel error -ss 30 -i $VD/mosaic.mp4 -frames:v 1 -q:v 2 $VD/mosaic.jpg
echo "$(date +%H:%M) $VD/mosaic.mp4"
