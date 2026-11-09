# Phase 3.3 videos (copy of the artifact page videos + full-resolution panels)

Artifact page: https://claude.ai/artifact/9KYjvUm2xmQqwYeTJVkDKL (version 8, 2026-11-09 09:58: mosaic replaced by the no-blank layout). Builder: `scripts/v33/site33.py`; tables `scripts/v33/page33.py`; QA `scripts/v33/qa33.py` (265/265 at 05:05: 1.0x verified against simulated time, native resolution, mosaic success-first order, records valid).
All rollouts are real counted trials, re-played from the logged transforms (render-only replay), physical grasp, original speed (1.0x), 0.4 s white separators.

| file | page section | content | source |
|---|---|---|---|
| mosaic.mp4 (+ mosaic.jpg) | Overall rollouts | 3x3 mosaic without blank panels (CLAUDE.md 2026-11-09): panels 1-6 seen grasps, 7-9 held-out families, task types mixed; 26 slots = 17 success + 9 failure per panel, 1,207 s (20.1 min), 234 distinct trials, 2610x1440, CRF 23 (21 stream-copied parts on the page) | `scripts/v33/mosaic33.py --ctrl a1 --set bench --layout split --target-s 1200`, results/phase_3_3/videos/mosaic.mp4 |
| full_quality/mosaic_crf20.mp4 | — | same mosaic at CRF 20 | results/phase_3_3/videos/mosaic_crf20.mp4 |
| panels/panel_seen_<0-5>.mp4, panel_heldout_<6-8>.mp4 (+ .json specs) | — | the nine mosaic panels, 870x480 each | results/phase_3_3/videos/panels |
| old_family_layout/ | — | the first round-1 mosaic (family x grasp-column layout, 10 labelled blank panel slots), superseded | results/phase_3_3/videos/old_family_layout |
| round2/ | round-2 page https://claude.ai/artifact/Pr2j41hy4dBYsS6Q5hXwdQ (v3) | BENCH01 (<= 1 fixture, no thin-box-upright goals) mosaic of a1c, no-blank layout, 22 slots (15 success + 7 failure), 926 s, 198 trials; panels, manifest, CRF 20 copy | results/phase_3_3/videos_r2 |
| mosaic_manifest.json | — | every shown trial (id, success, tool, grasp, family, object, constraint), pool sizes, blanks (10 labelled blanks where a panel had too few successes or failures) | results/phase_3_3/videos |
| compare.mp4 | Key result | same benchmark trials, left Phase 3.2 method, right Phase 3.3 method (a1): 9 trials only a1 solves, then 6 only the 3.2 method solves; 637 s, 1740x480 | `scripts/v33/compare33.py --ctrl a1`, compare_stack33.sh; compare_manifest.json |
| arcfix_dev.mp4 | Method | development trials, same trial: TCP-rotated arc (3.2) vs contact-point arc (a1); 127.5 s | results/phase_3_3/videos/arcfix_dev.json |
| fixture_attempts_dev.mp4 | What else was tried | development trials of the fixture combination F1 (not adopted) | results/phase_3_3/videos/fixture_attempts_dev.json |
| wm_tool_object_prediction.mp4 | What else was tried | W32 vs simulator (Phase 3.2 clip; W32 unchanged in 3.3) | results/phase_3_2/videos |
