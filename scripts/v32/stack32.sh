#!/usr/bin/env bash
# Phase 3.2 mosaics from the nine panel videos (3x3: rows reorientation / reposition / repose, columns 0-2 as in mosaic32.py).
# The panels are rendered one episode per job (0.7 GB each); rendering the 3x3 slot directly spawns nine simulator processes per job
# (about 13 GB) and was killed by systemd-oomd at 17:46. Stacking gives the same frames (each panel = one mosaic cell, identical slot timing).
#   bash scripts/v32/stack32.sh   (after every panel slot exists; concatenates the panels, then stacks; atomic outputs)
set -euo pipefail
cd "$(dirname "$0")/../.."
VD=results/phase_3_2/videos; E="env OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=2"
for att in physical frozen; do
  P=()
  for fam in reorientation reposition repose; do for c in 0 1 2; do
    pf=$VD/panels/panel_${att}_${fam}_${c}; [[ -f $pf.mp4 ]] || $E python scripts/v32/video32.py concat --spec $pf.json --out $pf.mp4; P+=(-i $pf.mp4)
  done; done
  out=$VD/mosaic_${att}.mp4
  if [[ ! -f $out ]]; then
    ffmpeg -y -loglevel error "${P[@]}" -filter_complex "[0][1][2]hstack=3[r0];[3][4][5]hstack=3[r1];[6][7][8]hstack=3[r2];[r0][r1][r2]vstack=3" -c:v libx264 -crf 20 -preset medium -pix_fmt yuv420p -r 30 -threads 8 $out.tmp.mp4
    mv $out.tmp.mp4 $out
  fi
  ffmpeg -y -loglevel error -ss 30 -i $out -frames:v 1 -q:v 2 ${out%.mp4}.jpg
  echo "$(date +%H:%M) $out"
done
