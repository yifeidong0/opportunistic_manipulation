#!/usr/bin/env bash
# Copy the Phase 2.13 page videos, posters, manifests and figures to interesting_results/213/ (copy, never move) and write its README from the manifests.
set -euo pipefail; cd "$(dirname "$0")/../.."; mkdir -p interesting_results/213
for f in results/phase_2_13/videos/*.mp4 results/phase_2_13/videos/*.jpg results/phase_2_13/videos/*.json; do [[ "$(basename "$f")" == test_* ]] || cp -u "$f" interesting_results/213/; done
cp -u results/phase_2_13/figures/*.png interesting_results/213/ 2>/dev/null || true
python3 - <<'PY'
import json, glob, os, time
rows = ["# interesting_results/213 — Phase 2.13 artifact videos (copies)", "", f"Written {time.strftime('%Y-%m-%d %H:%M CET')}. Page: artifacts/phase-2-13-contact-graphs/index.html (offline) and the published artifact named in RESULTS_213.md. Sources: results/phase_2_13/videos/ (rendered by scripts/v213/video213.py from results/phase_2_13/play/ logs).", "", "| file | page section | content | source records |", "|---|---|---|---|"]
for f in sorted(glob.glob("interesting_results/213/*.mp4")):
    m = json.load(open(f + ".json")) if os.path.exists(f + ".json") else {}; n = os.path.basename(f)
    sec = "Hero: growing graph" if n.startswith("hero") else "Twenty edges" if n.startswith("micro") else "Same scene, four strategies" if n.startswith("pair") else "Bridge-to-tip" if n.startswith("bridge") else "other"
    rows.append(f"| {n} | {sec} | {m.get('note') or m.get('rule') or m.get('playback') or ''} | arm {m.get('arm', '')} seed {m.get('seed', '')} ctx {m.get('ctx', '')} |")
open("interesting_results/213/README.md", "w").write("\n".join(rows) + "\n"); print(len(rows) - 6, "videos listed")
PY
