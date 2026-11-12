# Phase 3.6 artifact videos (copied 2026-11-11 23:25 CET; page published 2026-11-12 01:20 CET)

All videos: 1.0× simulation speed, native render (panel 890×480 with 250 px sidebar; mosaic 2670×1440), synchronised white separators (0.4 s),
every episode a counted record under results/phase_3_6/eval/ (QA 520/520 checks, scripts/v36/qa36.py). Curated order (successes first) — never a rate.

| file | page section | source |
|---|---|---|
| main_mosaic.mp4 / .jpg, main_panels/panel_0..8.mp4 | Ours on the fresh core benchmark (3×3 mosaic): ours36 on CORE36, panels 1–6 training target+tool, 7–9 held-out target or tool, 5 slots per panel (3 successes then 2 failures) | results/phase_3_6/videos/main/ (plan.json, mosaic_manifest.json) |
| ref_mosaic.mp4 / .jpg, ref_panels/ | Reference controller on the same core (a2rk_ref, same panel rule) | results/phase_3_6/videos/ref/ |
| cmp.mp4 / .jpg | Same CORE36 trial under the reference (left) and ours (right), 10 rows: ours-wins first, then reference-wins, then the rest | results/phase_3_6/videos/cmp/ |
| quartet.mp4 / .jpg | Effector × fixture quartets of the same base trial under ours36 (tool+fixture, tool/no fixture, bare+fixture, bare/no fixture), 8 rows | results/phase_3_6/videos/quartet/ |

Artifact URL and version: https://claude.ai/artifact/5rMytw6C7YJgsixVEuu47d (version 2, 2026-11-12 01:20 CET; results/phase_3_6/artifact/page.html built by scripts/v36/site36.py).
