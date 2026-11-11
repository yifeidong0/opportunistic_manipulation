# Phase 3.5 — interesting results (copies)

Copied 2026-11-10 19:20 CET (main_a2rk added 2026-11-11 05:30) from `results/phase_3_5/videos` (sources stay in place so the page can be rebuilt). Artifact page: see the line "Artifact" below (filled when published); page builder `scripts/v35/site35.py`; authoritative report `docs/cross_effector_wm_3_5/REPORT_35.md`.

Artifact: https://claude.ai/artifact/XHV6hhNcP4j39NwGxsJgLY (version 6, published 2026-11-11 06:30 CET; 35 files in 5 batches)

| folder | page section / content | size | source |
|---|---|---|---|
| `baseline/` (`mosaic.mp4` CRF 23, `mosaic_crf20.mp4`, 9 panels in `panels/`) | Legacy baseline (Phase 3.3 MPC + W32 under the rigid attachment, a1f) on the 1,039-trial core: panels 1–6 development-exposed tool or object, 7–9 never used in Phase 3.5 development; per panel 6 of 9 slots successes first | 9 slots, 6.6 min at 1.0×, 81 counted episodes | `results/phase_3_5/videos/baseline` |
| `main/` | Final controller (class-gated tipping skill + the same MPC, t35) on the core, same panel rule; 7 of 10 slots successes first | 10 slots, 7.9 min at 1.0×, 90 episodes | `results/phase_3_5/videos/main` |
| `main_a2rk/` | Best verified controller after the extension (legacy MPC + restored candidate pre-filter + orientation-first staged joint goals, a2rk; 638/1,039 = 61.4 % on the core, post-hoc) on the core, same panel rule; 6 of 9 slots successes first | 9 slots, 7.3 min at 1.0×, 81 episodes | `results/phase_3_5/videos/main_a2rk` |
| `compare/` | Same core task per row: columns legacy baseline / final controller / final controller with the learned tool-grasp (TG) selection (selection-suite record) | 12 slots, 9.8 min at 1.0×, 108 episodes | `results/phase_3_5/videos/compare` |
| `modes/` | The skill's measured stage sequences: rows complete (support → rotate → release → settle, no recovery) / contact lost → recovered → release / skill aborted; the label suffix is the measured task outcome (an aborted skill can still end in a task success through the MPC) | 4 slots, 4.0 min at 1.0×, 36 episodes | `results/phase_3_5/videos/modes` |

All videos: native resolution (panel 870×480, mosaic 2610×1440), 1.0× playback (one simulated second per second), synchronized slots with terminal-frame holds, 0.4 s white separators, no blank panels, every episode a counted record (`results/phase_3_5/eval/<set>/<controller>/<trial>.json`; `plan.json` / `mosaic_manifest.json` list them). Curated qualitative evidence (successes first), never a rate. QA: `python3 scripts/v35/qa35.py baseline main compare modes main_a2rk` (passed 2026-11-10: 285 / 312 / 249 / 150 checks; main_a2rk 285/285 on 2026-11-11 05:25).
