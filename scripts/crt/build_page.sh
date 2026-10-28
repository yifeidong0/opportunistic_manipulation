#!/usr/bin/env bash
# Build the CRT stage page from docs/crt/REPORT.md (authoritative): tables -> HTML fragment -> web-sized media.
set -e
cd "$(dirname "$0")/../.."
PYTHONPATH=src python scripts/crt/summarize.py
PYTHONPATH=src python scripts/crt/arms_figure.py
PYTHONPATH=src python scripts/crt/roles_figure.py
PYTHONPATH=src python scripts/crt/gallery.py select
PYTHONPATH=src python scripts/crt/correspondence.py
PYTHONPATH=src python scripts/crt/summarize.py > /dev/null
grep -qs "\"ldlj_form\": \"T3_vpeak2\"" results/crt/humanlike.json || PYTHONPATH=src python scripts/crt/humanlike.py   # re-run when missing or from the T^5 LDLJ (v1)
rm -rf results/crt_site/media
python scripts/contact_redistribution/build_report_page.py docs/crt/REPORT.md results/crt_site "Contact-Role Transfer" \
  "Stage report: physics-valid MANO hand demonstrations, and simpler students that hand the hand's contact roles to a jaw, tools and fixtures" fragment
for f in results/crt_site/media/*.mp4; do
  if [ "$(stat -c %s "$f")" -gt 4500000 ]; then
    ffmpeg -v error -y -i "$f" -vf "scale='min(1280,iw)':-2" -c:v libx264 -crf 30 -preset slow -pix_fmt yuv420p -an "$f.tmp.mp4" && mv "$f.tmp.mp4" "$f"
  fi
done
du -sh results/crt_site; ls results/crt_site/media | wc -l
