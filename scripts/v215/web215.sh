#!/usr/bin/env bash
# Web copies (900 px wide, 15 fps, crf 31) of every Phase 2.15 page video larger than 12 MB that has none yet; the page builder prefers *_web.mp4.
set -euo pipefail; cd "$(dirname "$0")/../.."
for f in results/phase_2_15/videos/*.mp4; do
  case "$f" in *_web.mp4) continue;; esac
  w="${f%.mp4}_web.mp4"; sz=$(stat -c %s "$f")
  if [[ ! -f "$w" && "$sz" -gt 12000000 ]]; then ffmpeg -y -loglevel error -i "$f" -vf "scale=900:-2,fps=15" -c:v libx264 -crf 31 -pix_fmt yuv420p -movflags +faststart "$w.tmp.mp4" && mv "$w.tmp.mp4" "$w"; echo "web copy $w $(stat -c %s "$w")"; fi
done
