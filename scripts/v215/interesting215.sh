#!/usr/bin/env bash
# Copy (never move) the Phase 2.15 page videos, their manifests and posters into interesting_results/215/ and write the README (user standard 2026-11-04).
set -euo pipefail; cd "$(dirname "$0")/../.."; D=interesting_results/215; mkdir -p "$D/mosaic_panels"
FJ=results/phase_2_15/artifact/files.json; URL="${1:-https://claude.ai/artifact/14ErBsyFKnPTSrgAsWw1to}"; VER="${2:-?}"
python3 - "$D" "$FJ" "$URL" "$VER" <<'PY'
import json, shutil, sys, time
from pathlib import Path
D, FJ, URL, VER = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text()), sys.argv[3], sys.argv[4]
SEC = {"gallery_wedge": "What is being tested (overview)", "pair_wedge": "Experiment 1 — same-scene play clips", "wm_w215": "Experiment 2 — world model vs simulator", "mpc_pairs": "Experiment 3 — same-trial MPC comparison"}
rows = []
for pub, src in FJ.items():
    src = Path(src)
    if src.suffix not in (".mp4", ".jpg"):
        continue
    full = src.with_name(src.name.replace("_web.mp4", ".mp4"))
    for f in sorted({src, full} | ({full.with_suffix(".mp4.json")} if full.with_suffix(".mp4.json").exists() else set())):
        if f.exists():
            shutil.copy2(f, D / f.name)
    sec = next((v for k, v in SEC.items() if src.name.startswith(k)), "—"); rows.append(f"| {full.name} | {sec} | {src} | {'web copy ' + src.name if src.name.endswith('_web.mp4') else 'as published'} |")
for d in Path("results/phase_2_15/videos/wm_w215_84").glob("clip_*.mp4"):
    shutil.copy2(d, D / "mosaic_panels" / d.name)
(D / "mosaic_slots").mkdir(exist_ok=True)
for d in Path("results/phase_2_15/videos/mosaic_ours215c.parts").glob("slot_*.mp4"):
    shutil.copy2(d, D / "mosaic_slots" / d.name)
(D / "README.md").write_text(f"""# Phase 2.15 artifact videos (copied {time.strftime('%Y-%m-%d %H:%M CET')})

Artifact: {URL} (version {VER}). Source directory: `results/phase_2_15/videos/`. Files are copies; the page is rebuilt by `scripts/v215/page215.py`. `mosaic_panels/` holds the 74 individual world-model-vs-simulator clips (full resolution) behind `wm_w215_vs_sim.mp4`; `mosaic_slots/` the 8 synchronised 3×3 slots (full resolution, 2550×1440) behind `mosaic_ours215c.mp4` (slim style: category names, trial id with held-out tags, goal type, measured status, tick; thin simulated-force arrows).

| file | page section | source path | note |
|---|---|---|---|
""" + "\n".join(rows) + "\n")
print("copied", len(rows), "entries")
PY
