#!/usr/bin/env bash
# Phase 2.12 video assets: page copies (downscaled, faststart) in artifacts/phase-2-12-h1-diagnosis/assets/, full-resolution copies in
# interesting_results/212/. Only finished videos (no .p*/.tmp parts). Idempotent: a copy newer than its source is kept. Atomic (tmp + mv).
set -euo pipefail
cd "$(dirname "$0")/../.."
SRC=results/phase_2_12/videos; A=artifacts/phase-2-12-h1-diagnosis/assets; I=interesting_results/212; mkdir -p "$A" "$I"
for v in "$SRC"/e*.mp4; do
  case "$v" in *.p[0-9]*.mp4|*.tmp.mp4) continue;; esac
  n=$(basename "$v" .mp4); w=1280; [[ $n == e1_* ]] && w=1600
  if [[ ! -f "$A/$n.mp4" || "$v" -nt "$A/$n.mp4" ]]; then
    nice -n 10 ffmpeg -y -loglevel error -threads 2 -i "$v" -vf "scale=$w:-2" -c:v libx264 -crf 28 -preset veryfast -pix_fmt yuv420p -movflags +faststart "$A/$n.tmp.mp4" && mv "$A/$n.tmp.mp4" "$A/$n.mp4"
  fi
  [[ -f "$SRC/$n.jpg" ]] && cp -u "$SRC/$n.jpg" "$A/$n.jpg"
  if [[ ! -f "$I/$n.mp4" || "$v" -nt "$I/$n.mp4" ]]; then cp "$v" "$I/$n.tmp.mp4" && mv "$I/$n.tmp.mp4" "$I/$n.mp4"; fi
done
ls "$A" | wc -l
