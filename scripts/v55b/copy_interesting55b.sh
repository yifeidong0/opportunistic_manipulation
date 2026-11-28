#!/usr/bin/env bash
# Copy (not move) the Phase 5.5b artifact videos and full-resolution sources to interesting_results/55b and write the README from
# results/phase_5_5b/videos/page_videos.json (file, page section, caption) plus the artifact URL given as $1.
set -u; cd "$(dirname "$0")/../.."
URL=${1:-"(artifact URL pending)"}; O=interesting_results/55b; mkdir -p $O/videos $O/figures
cp -p results/phase_5_5b/videos/*.mp4 $O/videos/ 2>/dev/null; cp -p results/phase_5_5b/figures/*.png $O/figures/ 2>/dev/null
python3 - "$URL" <<'PY'
import json, os, sys, time
from pathlib import Path
url = sys.argv[1]; V = json.loads(Path("results/phase_5_5b/videos/page_videos.json").read_text()) if Path("results/phase_5_5b/videos/page_videos.json").exists() else []
L = ["# Phase 5.5b interesting results", "", f"Copied {time.strftime('%Y-%m-%d %H:%M %Z')}. Artifact page: {url}. Page source: results/phase_5_5b/artifact/index.html (built by scripts/v55b/site55b.py).", "",
     "Videos are copies at native render resolution (1.0x simulation speed, 3 frames per 0.1 s control tick at 30 fps, x264 CRF <= 23); the page serves the same files, split into stream-copied parts of <= 14 MB where needed.", "",
     "| File | Page section | Content | Source |", "|---|---|---|---|"]
for v in V:
    L.append(f"| videos/{v['file']} | {v['section']} | {v['caption']} | results/phase_5_5b/videos/{v['file']} (spec: {v.get('spec', '–')}) |")
L += ["", "Figures: figures/*.png from results/phase_5_5b/figures (captions in captions.json there)."]
Path("interesting_results/55b/README.md").write_text("\n".join(L) + "\n"); print("README written,", len(V), "videos")
PY
