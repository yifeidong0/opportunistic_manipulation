# Phase 3.4 — interesting results (copies)

Copied 2026-11-10 08:12 CET from `results/phase_3_4` (sources stay in place so the page can be rebuilt). Artifact page: https://claude.ai/artifact/3MrrP7EXA7PizTfjxiG9Ta (version 6); page builder `scripts/v34/site34.py`.

| file | page section / content | size | source |
|---|---|---|---|
| `compare/mosaic.mp4` (+ `mosaic_crf20.mp4`, 9 panels in `compare/panels/`) | Same test task, three selectors (universal fixed / geometry / world model) | 6 slots, 5.5 min at 1.0×, 54 episodes | `results/phase_3_4/videos/compare` |
| `fixtures/mosaic.mp4` (+ `mosaic_crf20.mp4`, 9 panels in `fixtures/panels/`) | Same dev task and tool-grasp, three fixture options | 5 slots, 5.0 min at 1.0×, 45 episodes | `results/phase_3_4/videos/fixtures` |
| `ours/mosaic.mp4` (+ `mosaic_crf20.mp4`, 9 panels in `ours/panels/`) | Overall test rollouts of the world-model selector (tool + grasp + fixture), success-first | 9 slots, 6.0 min at 1.0×, 81 episodes | `results/phase_3_4/videos/ours` |
| `ranking/mosaic.mp4` (+ `mosaic_crf20.mp4`, 9 panels in `ranking/panels/`) | One dev task per slot, its configurations in the world model's ranking order | 8 slots, 7.3 min at 1.0×, 72 episodes | `results/phase_3_4/videos/ranking` |
| `tools/mosaic.mp4` (+ `mosaic_crf20.mp4`, 9 panels in `tools/panels/`) | Same dev task, three different tools | 3 slots, 2.8 min at 1.0×, 27 episodes | `results/phase_3_4/videos/tools` |
| `transfer/mosaic.mp4` (+ `mosaic_crf20.mp4`, 9 panels in `transfer/panels/`) | Objects outside W32 training: same task, three selectors (universal fixed / geometry / world model) | 3 slots, 2.1 min at 1.0×, 27 episodes | `results/phase_3_4/videos/transfer` |
| `universal/mosaic.mp4` (+ `mosaic_crf20.mp4`, 9 panels in `universal/panels/`) | Block-B tasks where the two universal configurations disagree (outcome-count choice / model-average choice / per-task model choice) | 4 slots, 4.0 min at 1.0×, 36 episodes | `results/phase_3_4/videos/universal` |

Figures (`figures/`): `catalog_grasps.png` (the 8 tool-grasp choices), `fixture_options.png`, `dev_matrix.svg` (dev crossed matrix), `grasps/*.png` (one tile per grasp).
All videos: native resolution (panel 870×480, mosaic 2610×1440), 1.0× playback, 0.4 s white separators, synchronized slots, no blank panels; curated qualitative evidence (never a rate). QA: `python3 scripts/v34/qa34.py`.
