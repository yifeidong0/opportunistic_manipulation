#!/usr/bin/env bash
# Build the oct29 page from docs/oct29/REPORT.md (authoritative): analysis tables -> video section -> HTML -> web-sized media,
# and the flat single-file snapshot docs/oct29/oct29_method_and_results.md.
set -e
cd "$(dirname "$0")/../.."
PYTHONPATH=src python scripts/crt/oct29_analysis.py
PYTHONPATH=src python scripts/crt/oct29_videos.py md
rm -rf results/oct29_site/media
python scripts/contact_redistribution/build_report_page.py docs/oct29/REPORT.md results/oct29_site "Extrinsic Dexterity Boundary" \
  "When a parallel gripper with tools and fixtures can stand in for a dexterous hand: designs, boundary sweeps and hypothesis tests (oct29)" fragment
for f in results/oct29_site/media/*.mp4; do
  [ -e "$f" ] || continue
  if [ "$(stat -c %s "$f")" -gt 3500000 ]; then
    ffmpeg -v error -y -i "$f" -vf "scale='min(1280,iw)':-2" -c:v libx264 -crf 30 -preset slow -pix_fmt yuv420p -an "$f.tmp.mp4" && mv "$f.tmp.mp4" "$f"
  fi
done
python scripts/crt/flatten_oct29.py docs/oct29/oct29_method_and_results.md "${1:-$(date +%F\ %H:%M)}"
du -sh results/oct29_site; ls results/oct29_site/media | wc -l
