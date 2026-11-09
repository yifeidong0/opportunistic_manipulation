#!/usr/bin/env bash
# Phase 3.3 same-trial comparison: concatenate the left (Phase 3.2 method) and right (Phase 3.3 method) slot renders, then stack side by side (atomic).
set -euo pipefail
cd "$(dirname "$0")/../.."
O=results/phase_3_3/videos/compare; E="env OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=2"
for s in left right; do [[ -f $O/$s.mp4 ]] || $E python scripts/v33/video33.py concat --spec $O/$s.json --out $O/$s.mp4; done
ffmpeg -y -loglevel error -i $O/left.mp4 -i $O/right.mp4 -filter_complex "[0][1]hstack=2" -c:v libx264 -crf 20 -preset medium -pix_fmt yuv420p -r 30 -threads 8 results/phase_3_3/videos/compare.tmp.mp4
mv results/phase_3_3/videos/compare.tmp.mp4 results/phase_3_3/videos/compare.mp4; echo "$(date +%H:%M) compare.mp4"
