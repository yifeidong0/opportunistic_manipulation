# Phase 2.7 plan — twelve target objects and a cross-object world model

Question: play knowledge was collected on one object (57 mm cube). Does the effect library / world model / planner transfer to other target objects, and can a cross-object world model trained on several objects generalise to unseen ones?

## Objects (`scripts/p27_make_objects.py` → `configs/oplay/objects_2_7.json`, hull statistics only)
12 YCB objects, largest extent 40–130 mm, ≤ 1 kg, near-duplicates dropped, at most 3 per hull family: cups-g, medium clamp, lego duplo c, mug, pear, pudding box, tomato soup can, large marker, gelatin box, toy airplane c (flip goals defined: ≥ 2 stable faces), golf ball and softball (round: yaw goals only). The effect library keys records by object shape (`shape`) and body-frame effects, so cross-object retrieval is a measured question, not assumed.

## Stages
1. **Object play** (running): 12 objects × 4 training effectors (apple, sugar box, marker, fork) × 8 000 ticks, fixture-aware play, no seeding. `results/oplay27/play/o1/<object>/<effector>/ds`.
2. **Zero-shot from the cube**: Phase 2.5 final planner with L40 (cube library) + W40 (cube model) on every object, 5 starts × goals, 4 effectors → how far does cube knowledge carry (expected: yaw transfers, flips do not).
3. **Cross-object library and model**: L-obj = union of object play libraries; W-obj = cross-object ensemble (`train-wm --cond-object`: per-object batches, 29-d hull descriptor input, `set_object` at evaluation). Train on 8 objects, hold out 4 (one per family where possible), 5 starts × goals × 4 effectors on all 12 → in-domain-object vs unseen-object success; compare with (2) and with per-object libraries alone.
4. **Boundary analysis**: success vs object family, stable-face count, size, mass; flip taxonomy per object.
5. **Adaptation if poor**: object-shape-aware retrieval (match the stored record's object descriptor to the current object), object-conditioned proposals (patch sampling already uses the object hull), and longer play for the hardest objects.

## Code done (2026-10-31 08:30)
`MeshObject` targets end to end (`--object mesh:<id>`), stable-face detection fixed (true 2-D convex hull), `EnsembleWorldModel.set_object / object_descriptor / cond_object`, trainer object groups, `--cond-object`, evaluation sets the model's object.

## Rules
Same as Phase 2.5; branch `oct_31_target_objects_2_7` and its own page once 2.6 is launched. Test objects' play data never enter W-obj or L-obj.

Page: https://claude.ai/artifact/9LWbLHTfhvnVXuPLubAJwM (v1 skeleton, 2026-10-31 08:35). Zero-shot cells chained after the 2.6 cells (unit p27_chain_zs); object play half B chained after the 2.5 evaluation.
