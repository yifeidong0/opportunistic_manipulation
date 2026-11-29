# Phase 3.11b — play-data scaling of the world model: artifact videos (copy)

Page: https://claude.ai/artifact/QZvKFCs21NZbJiwZcfypLD (private), version 1 (id 1795433444-3e6a), published 2026-11-23 12:31 CET.
Page source: results/phase_3_11b/artifact/index.html (built by scripts/v311b/site311b.py from results/phase_3_11b/analysis/scale311b.json and
results/phase_3_11b/artifact/videos.json). Report: docs/cross_effector_wm_3_11b/REPORT_311b.md (Chinese), RESULTS_311b.md (English).
All videos: 1.0× simulation time, 0.4 s white separators, x264 at native render resolution (no downscaling).

| file | page section | content | source |
|---|---|---|---|
| wmscale_n2.mp4 (+ .json manifest) | Qualitative: world model against the simulator | 10 held-out Phase 3.11 play segments; recorded simulator + ×0.01/×0.1/×1/×10/×100 world models driving the same executor on their own predictions (PREDICTED); 92 s, 1770×720 | results/phase_3_11b/videos/wmscale_n2.mp4, scripts/v311b/wmvid311b.py |
| compare_p1.mp4 | Same scenes, three world models (part 1) | scenes 1–3, Ours with ×0.01 / ×1 / ×100 world models, synchronized, sidebar; 168.8 s, 2670×480 | results/phase_3_11b/videos/cmp/compare_p1.mp4 (stream copy of slots 0–2) |
| compare_p2.mp4 | Same scenes, three world models (part 2) | scenes 4–6; 208.8 s, 2670×480 | results/phase_3_11b/videos/cmp/compare_p2.mp4 (stream copy of slots 3–5) |
| compare.mp4 | not on the page (full concatenation) | all six scenes, 377.6 s, 16 MB | results/phase_3_11b/videos/cmp/compare.mp4 |
| compare_slots/slot_000–005.mp4 | per-scene panels | one file per scene (3 synchronized columns) | results/phase_3_11b/videos/cmp/compare.parts/ |
| compare.json | – | scene spec (records, captions, caps) | scripts/v311b/vidspec311b.py |
| scale311b.png | Accuracy and success against data | offline error and closed-loop success vs training ticks | scripts/v311b/anal311b.py |

Scene rules (fixed before rendering): same-scene video — per stratum the first support-change and first other task in sha256('vid311b|id') order,
valid in the registered record; WM video — per family group the first two segments in wmvid311.pick order whose executor starts from the logged
state (one poke segment skipped). Six / ten clips are illustrative, not a success-rate estimate.
Corrections: failure labels read "failure (None)" in slots 2 and 4 of the first render; both re-rendered (09:02, 10:44) before publication; the
superseded parts are kept as *.old under results/phase_3_11b/videos/cmp/.
