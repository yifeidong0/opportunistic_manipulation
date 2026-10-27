#!/usr/bin/env bash
# Build the GCT stage page from docs/gct/REPORT.md (authoritative): tables -> HTML fragment -> web-sized media.
set -e
cd "$(dirname "$0")/../.."
python scripts/gct/summarize.py
PYTHONPATH=src python scripts/gct/summary_figure.py
PYTHONPATH=src python scripts/gct/redistribution_figure.py
PYTHONPATH=src python scripts/gct/ablation_figure.py
[ -n "$REEL" ] && python scripts/gct/grid.py reel --out results/gct/media/reel.mp4
python scripts/contact_redistribution/build_report_page.py docs/gct/REPORT.md results/gct_site "Geometry-General Contact Transfer" \
  "Stage report: one dexterous demonstration, many simple-gripper strategies whose object follows the teacher's object" fragment
for f in results/gct_site/media/*.mp4; do
  if [ "$(stat -c %s "$f")" -gt 4500000 ]; then
    ffmpeg -v error -y -i "$f" -vf "scale='min(1280,iw)':-2" -c:v libx264 -crf 30 -preset slow -pix_fmt yuv420p -an "$f.tmp.mp4" && mv "$f.tmp.mp4" "$f"
  fi
done
du -sh results/gct_site; ls results/gct_site/media | wc -l
