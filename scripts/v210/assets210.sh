#!/usr/bin/env bash
# Copy the Phase 2.10 videos into the page's asset folder, compressed for the web (H.264, faststart) with a poster frame each.
# A missing source is skipped. bash scripts/v210/assets210.sh
cd "$(dirname "$0")/../.."; A=artifacts/cross-effector-wm-2-10/assets; mkdir -p $A
put() {  # source name width
  [ -f "$1" ] || { echo "missing $1"; return; }
  [ -f "$A/$2.mp4" ] && [ "$A/$2.mp4" -nt "$1" ] && return
  ffmpeg -y -loglevel error -i "$1" -vf "scale=$3:-2" -c:v libx264 -preset veryfast -crf ${4:-28} -pix_fmt yuv420p -movflags +faststart -an "$A/$2.tmp.mp4" && mv "$A/$2.tmp.mp4" "$A/$2.mp4"
  ffmpeg -y -loglevel error -ss 3 -i "$A/$2.mp4" -frames:v 1 -vf "scale=$3:-2" "$A/$2.jpg"
  echo "$2 $(du -h $A/$2.mp4 | cut -f1)"
}
C=results/oplay210/clips
put $C/mosaic_ours/mosaic.mp4 mosaic_ours 1600 30
put $C/mosaic_base29/mosaic.mp4 mosaic_base29 1600 30
put $C/2x3/panel_2x3.mp4 panel_2x3 1500 28
for f in reorientation reposition repose; do put $C/pairs_$f/pairs.mp4 pairs_$f 1100 29; done
put $C/wm_a/all.mp4 wm_a 960 28
put $C/wm_c5w/all.mp4 wm_c5w 960 28
put $C/play/all.mp4 play 960 28
put $C/fixpairs/fixpairs.mp4 fixpairs 1100 29
put $C/abl_planner/pairs.mp4 abl_planner 1100 29
put $C/abl_wm/pairs.mp4 abl_wm 1100 29
put $C/mpc/ours_rec.mp4 mpc_ours 1200 28
put $C/mpc/base29_rec.mp4 mpc_base29 1200 28
du -sh $A
