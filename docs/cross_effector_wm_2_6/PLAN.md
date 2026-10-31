# Phase 2.6 plan — grasp pose of the held tool as a second axis of variation

Question: the pipeline conditions on the tool's TCP-frame geometry (surface descriptor, library effect records keyed by contact geometry). A different grasp of the same tool changes that geometry and the affordances it exposes (handle out vs bowl out for a spoon, long vs short protrusion). Does success survive a grasp change zero-shot, and which grasps break it?

## Variants (hull-derived, `envs/effector_library.py: mount_from_hull(variant=…)`, ids `ycbg:<asset>@<variant>`)
| variant | mount rule | what changes |
|---|---|---|
| default | smallest fitting extent in the jaw, longest extent out, 30 mm inside | reference (Phase 2.5 cells) |
| deep | 70 mm inside the jaw | shorter protrusion, stiffer lever |
| mid | gripped at the hull centre | both ends protrude, shortest lever |
| flip | the other end is gripped | the thick end (bowl, head) is the working end |
| side | grasp axis = second-smallest extent (if ≤ 80 mm) | different faces along the closing axis; different protrusion face |
Roll variants (tool rotated about the closing axis) exist in code but were not evaluated. Correction 2026-10-31: an earlier version of this line said they intersect the finger bodies in simulation; that was never tested.

## Protocol
1. Tools: 2 per hull family from the Phase 2.5 training split (seeded) → 10 tools × up to 4 variants, hybrid final planner (two-stage + brace), L40 + W40, 5 starts × 3 goals, zero-shot (no variant play). Cells `results/oplay26/eval_var/hyb_w40_a300/<asset>@<variant>`; reference = the same tools' default-grasp cells of Phase 2.5.
2. Analysis: success vs variant, vs protrusion change, vs family; flip taxonomy per variant.
3. Adaptation if poor (ordered by cost): (a) library retrieval keyed by the TCP-frame descriptor similarity of the stored record's effector and the current one (down-weight records whose grasp geometry differs); (b) play on variants (4 tools × 4 variants × 8 000 ticks) → L40+V library, same evaluation → does variant play transfer across tools; (c) retrain W40 with variant data.
Go / no-go for (b): run it if the zero-shot drop is ≥ 15 points on any variant family.

## Rules
Same as Phase 2.5; branch `oct_31_grasp_variants_2_6` and its own page once the 2.5 evaluation is frozen.

Page: https://claude.ai/artifact/4djFyTGLcb3W7Hwus8Czmk (v1 skeleton, 2026-10-31 08:35). Cells chained after the 2.5 evaluation (unit p26_chain).

## Run log
| 10:52 | 39 variant cells done (3 parallel, 45 min). Totals vs default 124/150: side 112/135 (83 %), mid 120/150, flip 120/150 (80 %), deep 107/150 (71 %). Go/no-go for variant play not met (largest drop 12 points). RESULTS.md written; branch for 2.7 cut. |
