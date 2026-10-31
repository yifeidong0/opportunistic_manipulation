# Phase 2.5 plan — scaling effector categories (40 training / 10 test YCB effectors)

Branch `oct_31_scale_effectors_2_5` (from Phase 2.4 final). Question: does the Phase 2.4 pipeline (goal-free fixture-aware play → effect library + cross-effector ensemble world model → hybrid skill-MPC with brace prior) keep its success when the effector set grows from 15/5 to 40/10, and where does it break?
Baseline to beat (Phase 2.4 final, 300 steps): 72 % in-domain (4 effectors), 69 % held-out (5 effectors), flip90 14/40.

## Split (hull statistics only, `scripts/p25_make_split.py` → `configs/oplay/split_2_5.json`)
57 usable effectors → near-duplicates by hull family/extents/volume dropped → 50; test = 10, family-stratified (box 2, irregular 2, elongated 2, round 3, cylinder 1), containing the five previous held-out effectors. Three former training effectors (potted meat can, lemon, peach) land in the test set: their earlier play data are excluded from every 2.5 library and model.

## Stages
1. **Play G6** (running): 27 training effectors without a fixture-aware pass × 16 000 ticks, seeded with the libraries of the 13 training effectors that have one. Parallel 5, ~3 h.
2. **Library L40** = G1–G4 + G5 (13 effectors) + G6 (27). **World model W40**: w768 architecture, cond_mode both, all training datasets (GPU, ~2 h).
3. **Evaluation**: final 2.4 planner json on 40 training (5 starts × 3 goals) and 10 test effectors (5 starts × 3 goals), library-only and hybrid; model-only + ranking diagnostic on the 10 test effectors. Report by family, by protrusion, by hull volume.
4. **Boundary analysis**: which families / sizes fail (flip taxonomy per effector); compare 15-effector library vs 40-effector library on the same 10 test effectors (does more effector diversity help zero-shot?).
5. **Adaptation if results are poor**: candidates are (a) library retrieval keyed by effector-geometry descriptor similarity (down-weight dissimilar effectors), (b) per-family flip-record boost, (c) two-stage approach-then-tilt proposals for flips (also the Phase 2.4 recommendation).

## Flip thread (continues from 2.4, user: "flip can further improve")
Oracle on the same 24 proposals flips 21/40, ours 14/40. Planned: analyse oracle flip failures at braced states (object already at the step) from the recorded traces; implement two-stage proposals as a generic composition (leg 1 pushes toward the fixture, leg 2 re-contacts the far face and lifts); evaluate on the 4 Phase 2.4 in-domain effectors first (10 starts), then in the 2.5 protocol.

## Rules
All jobs through the guard (≤ 5 play, ≤ 4 planner cells, 1 GPU job); page refreshed every 30 min with "not run" for unfinished cells; nothing from earlier phases overwritten; selection code never reads names.
