# Phase 3.3 videos (copy of the artifact page videos + full-resolution panels)

Artifact page: https://claude.ai/artifact/9KYjvUm2xmQqwYeTJVkDKL (version 5, 2026-11-09 06:25). Builder: `scripts/v33/site33.py`; tables `scripts/v33/page33.py`; QA `scripts/v33/qa33.py` (265/265 at 05:05: 1.0x verified against simulated time, native resolution, mosaic success-first order, records valid).
All rollouts are real counted trials, re-played from the logged transforms (render-only replay), physical grasp, original speed (1.0x), 0.4 s white separators.

| file | page section | content | source |
|---|---|---|---|
| mosaic.mp4 (+ mosaic.jpg) | Overall rollouts | 3x3 mosaic, 26 slots = 17 success slots then 9 failure slots per panel, 1,258 s (21.0 min), 2610x1440, CRF 23 (page copy, 13 stream-copied parts on the page) | `scripts/v33/mosaic33.py --ctrl a1`, results/phase_3_3/videos/mosaic.mp4 |
| full_quality/mosaic_crf20.mp4 | — | same mosaic at CRF 20 | results/phase_3_3/videos/mosaic_crf20.mp4 |
| panels/panel_<family>_<col>.mp4 (+ .json specs) | — | the nine mosaic panels, 870x480 each (rows reorientation / reposition / repose; columns 0 seen conventional end, 1 seen other end / both, 2 held-out family) | results/phase_3_3/videos/panels |
| mosaic_manifest.json | — | every shown trial (id, success, tool, grasp, family, object, constraint), pool sizes, blanks (10 labelled blanks where a panel had too few successes or failures) | results/phase_3_3/videos |
| compare.mp4 | Key result | same benchmark trials, left Phase 3.2 method, right Phase 3.3 method (a1): 9 trials only a1 solves, then 6 only the 3.2 method solves; 637 s, 1740x480 | `scripts/v33/compare33.py --ctrl a1`, compare_stack33.sh; compare_manifest.json |
| arcfix_dev.mp4 | Method | development trials, same trial: TCP-rotated arc (3.2) vs contact-point arc (a1); 127.5 s | results/phase_3_3/videos/arcfix_dev.json |
| fixture_attempts_dev.mp4 | What else was tried | development trials of the fixture combination F1 (not adopted) | results/phase_3_3/videos/fixture_attempts_dev.json |
| wm_tool_object_prediction.mp4 | What else was tried | W32 vs simulator (Phase 3.2 clip; W32 unchanged in 3.3) | results/phase_3_2/videos |
