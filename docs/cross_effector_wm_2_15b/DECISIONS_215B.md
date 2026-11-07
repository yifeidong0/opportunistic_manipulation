# Phase 2.15b decisions

## 1. Scope (2026-11-07 12:18 CET)
See PLAN_215B.md. Parts A (gap diagnosis), B (scoop family), C (mosaics). pom215 training launched at the same time (GPU), before any 2.15b result.

## 2. A1 data view and variants (12:22)
The Phase 2.8 outcome-model trainer reads `<object>/<tool>/ds/effect_library.json`; the 2.15 play writes per-scene `rec_*.json` with the same record schema (eff, theta, effect, graph q0/q1/p0/p1/pre_p/pre_q/q_goal) but no fixture box in the graph. `scripts/v215b/pomdata215.py` builds the view (60 (object, tool) files, 38,755 records from the 105 COMPLETE sessions of G0cw s1 + G0c s1) and attaches the scene's fixture box as fix_c / fix_h. **Limitation:** the trainer's fixture features assume an axis-aligned box; the turned-wall family (yaw ≈ 30°) is represented by its unrotated box, so fixture features are approximate for 15 of 60 contexts (recorded, not corrected today). Training: GPU, 6,000 steps, held-out objects pudding box and wood block (as for V). Variants registered: `ours215c_pom215` (retrained outcome model) and `ours215c_wmonly` (w_wm 1.0). Evaluation plan: face-with-fixture stratum (240 trials), paired against ours215c and r1_m3h; keep rule as in PLAN_215B Part A.
