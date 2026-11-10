# Phase 3.5 plan (frozen hypotheses, budgets, protocol)

Written 2026-11-10 12:40 CET (session start 12:12, deadline 2026-11-11 03:12). Assignment: `CLAUDE_INSTRUCTIONS_35.md`. Branch `nov_5_contact_graph_2_13`, start commit 18bfd22.

## Question
Under a **fixed tool-to-gripper transform** (rigid attachment from reset, no acquisition, no slip), does a contact-closed tipping skill with
measured mode verification, trained on graph-guided play, plus learned skill outcomes, improve manipulation over the Phase 3.3 controller a1,
and does learned tool/grasp selection over a broad catalog beat one fixed configuration?

## Pre-declared hypotheses (Holm correction over H1, H2; paired exact McNemar; two-sided alpha 0.05)
- **H1 (controller):** the final Phase 3.5 controller beats the legacy frozen-grasp baseline `a1f` (a1 = W32 + arc_tip, slip head clamped, no slip cost) on the whole eligible broad core (MANIFEST_35_full, 1,039 trials), same tool/reference grasp/fixture/seed per trial.
- **H2 (selection):** Learned TG selection beats the development-chosen universal fixed configuration on the selection suite (same 1,039 tasks) under the same Phase 3.5 inner controller.
- Decision threshold: a paired difference whose Holm-adjusted p < 0.05 with a positive 95 % interval. Otherwise the hypothesis is reported as not supported.

## Settings frozen before outcomes
- Attachment: `src/opportunistic_play/phase35/env35.py` (`OPlayRigidTool-v0`): tool placed at `T_WT = T_WG(START_QPOS) T_GT` at reset, locked by a six-DoF SAPIEN drive (limits 0, stiffness 2e6, damping 2e4), tool–gripper collisions disabled (collision-group bit), fingers closed to the grasp width for display only; **v2 (13:45, before any frozen result): rotational-inertia floor 1e-3 kg m² on the tool body** (v1 showed angular drift up to tens of degrees under impact for slender tools; see RUN_LOG). Engineering check (`scripts/v35/test_mount35.py`, `test_drift35.py`): 0.00 mm / 0.03° deflection under 25 N sustained lateral tip load; impact spikes above the 45 N reflex band can rotate slender tools (fork: 3.7° at an 85 N impact). Every record stores the maximum mount drift; episodes above 2 mm / 2° are flagged and counted as a physics-error bucket.
- Catalog `CATALOG_35.json` (sha dd0edceb…): 54 YCB assets tried, 47 with feasible grasps, 170 fixed grasps (≤ 4 per tool, one per family in the order T-handle, A-handle, T-head, T-mid, fallback A-head; geometric proposal of Phase 3.2, no outcome labels; mount check: tool above the table at START_QPOS). Reference grasp = first family present. Mug replaced by the adjustable wrench in the smoke six (only 3 feasible grasp families).
- Core `MANIFEST_35_full.json`: Phase 2.10b official suite (1,080) minus 41 thin-box-upright exclusions = **1,039 trials**, 20 tools, 36 objects; fixtures none 347 / wall 296 / step 205 / block 127 / rail 64; strata reorientation yaw 180 / face 160, reposition 360, repose yaw 180 / face 159.
- Selection `MANIFEST_35_selection.json`: the same 1,039 tasks; the historical tool is provenance only.
- Smoke `MANIFEST_35_smoke.json`: 6 tools × 4 grasps × 6 objects × {none, fixture} = 288 cells; scenes from the Phase 2.10 v2 suite (0/1 fixture, converted goals; development-exposed), face probes first (74 face cells, the rest yaw / position regression).
- Development objects: 6 quantiles of hull thinness among the 36 core objects (Epson ink cartridge, Wooden ABC blocks, pudding box, letter holder, bunny rattle, plant container). Confirmation set `MANIFEST_35_dev.json`: 105 face tasks (v2 scenes) on the 30 other objects.
- Episode cap 600 ticks (0.1 s, 60 simulated s); success = 30° / 3 cm, three settled ticks after contact (Gate of Phase 2.10, unchanged); exclusions per `SPLITS_35.json`.

## Budget projection (hour 0:30)
Measured: a1f core trial 19 s wall for 294 ticks (no acquisition), ≈ 40 s per 600-tick episode on one worker. 14 workers (bdex.slice, 3 GB cap each, 8 GB free floor).
- Core a1f 1,039 + core final 1,039 ≈ 2,100 episodes ≈ 1.7 h of the machine. Smoke 288 × 2 ≈ 0.5 h. Selection arms (universal fixed, random, geometry, learned T/G/TG, category-fixed; shared runs deduplicated) ≤ 6 × 1,039 ≈ 5 h. Collection U/G/GB ≈ 4 worker-hours; W35 training ≈ 0.5 h GPU; O35 minutes.
- Schedule: baseline core + smoke now (12:38); teacher gate by 14:30; collection 14:30–16:30; W35/O35 by 17:30; planner + dev selection by 19:30; **freeze 20:12** (hour 8); full evaluation 20:12–01:00; analysis, videos, page 01:00–03:00.

## Matched comparisons (declared)
| Component | Comparison |
|---|---|
| Contact feedback | tip skill open-loop (time-indexed arc) vs feedback executor, same contexts (smoke subset) |
| Graph/boundary data | W35 trained on U vs G vs GB play at matched ticks (held-out prediction error, ranking regret) |
| Learned models | geometry teacher, WM-only, outcome-only, combined ranking on the dev selection matrix |
| Skill sequence | one-stage greedy (a1f) vs two-stage mode planning (final) on the core |
| Historical bridge | a1 physical (Phase 3.3 records) vs a1f rigid: contextual only, never subtracted |

Video-selection rules frozen with the freeze (success-first two thirds, distinct counted episodes, no blanks).

## Freeze (2026-11-10 16:40 CET, hour 4:28)
- **Final controller `t35`** (CONTROLLERS_35.json): class-gated two-stage controller — the tip35 skill (iteration-4 parameters) runs first when the task is push-tippable by geometry (0.8 H > d/μ, μ 0.6) or a blocker lies in the fall direction; the a1f MPC (W32 + arc_tip) plans from the measured state afterwards and on every other task. Development evidence (smoke, paired): t35 172/288, a1f 171/288, a1f + W35gb 167/288, skill-first t35d 119/224 vs 132/224. The rule "best paired development success" picks t35 by one cell; the difference is within noise and is reported as such.
- **Selection suite** (SELECTIONS_FREEZE_35.json, selections sha e6b3e2c7225e): V35 fitted on the t35 smoke outcomes (task-level LOO AUC 0.74–0.77; within-task ranking AUC 0.31 / 0.64); universal fixed = 042_adjustable_wrench:g1 (10/12 dev cells), geometry rule = 033_spatula:g0; TG chose 15 distinct configurations over the 1,039 tasks, T 3, G 3, random 170. Primary arms (fixed, random, geo, TG) = 4132 unique runs, secondary (T, G, bin-fixed) 2952; executed in salted-hash task order; pending counts will be reported.
- Video-selection rules: `scripts/v35/plans35.py` docstring (success-first two thirds per panel, distinct counted episodes, no blanks, 1.0×).
- Hypothesis tests unchanged: H1 t35 vs a1f on the core (paired exact McNemar), H2 TG vs fixed on the selection suite, Holm over the two.
