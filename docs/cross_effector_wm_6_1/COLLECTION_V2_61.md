# Phase 6.1 collection v2: low fixtures, more fixture flips, more large-object edge flips, fewer objects off the table

Written 2026-11-28 11:15 on the workstation (yif-aloe), DECISIONS_61 D25; updated 11:35. **Status: implemented (commit 01c15584) and running
on the workstation since 11:31** (roots issued after that time; roots of workers already running finish as v1). **The laptop still collects
v1** until it pulls and restarts (§5). Records carry `phase61.variant.collection_version = "v2"` (absent = v1).

## 1. Requirements (user, 2026-11-28, after the 100-transition data video)

1. More data in which the object's **support face changes through contact with the fixture** (fixture pivots / flips).
2. **Avoid pushing objects off the table.**
3. **Fixtures low: no fixture taller than 1.5 cm.**
4. More **large objects pushed to the table edge so that a corner overhangs, then lifted at that corner to flip them** (edge flips).
   Small objects pushed to the edge easily fall off, so this applies to large objects only.

These supersede DECISIONS_61 D21 ("no further collection-policy changes for composition") for the points above.

## 2. Evidence from the data so far (workstation only)

Data: 32 719 non-perturbation transitions of 399 finished roots, roots 50000+, collected 10:16-11:12 on yif-aloe (all v1). Script:
`scripts/v61/stats_fx61.py` (definitions below). Laptop data not included.

Definitions (measured from the per-tick branch stores):
- *face change*: the record's `face_change` flag (support face differs at the settled end).
- *fixture contact*: the fixture contact token (pair index 2, `step`, in `tokens[:, 2, 0]`) is active at any tick of the transition.
  "Face change with fixture contact" is a co-occurrence, not proof that the fixture caused the flip.
- *lost* (approximation used here): settled object COM at the end of the transition beyond the table edge (y < -0.22 m) or below the
  table top by more than 2 cm. The runner's registered rule (LOSS54: COM drop > 12 cm, past the edge, or > 0.6 m away) is used for executed
  roots below.

| Quantity | Value |
|---|---|
| Face change, all transitions | 4 479 / 32 719 (13.7 %) |
| Face change with fixture contact | 1 191 / 32 719 (3.6 %) |
| Fixture pivot primitive (`hpivot`) | 508 / 32 719 (1.6 %); face change in 36 / 508 (7.1 %) |
| Edge flip primitive (`eflip5`) | 1 732 / 32 719 (5.3 %); face change in 253 / 1 732 (14.6 %) |
| Push-to-edge preparation (`to_edge`) | **0** transitions |
| Lost, all transitions (approx.) | 773 / 32 719 (2.4 %) |
| Lost, edge source (approx.) | 500 / 11 179 (4.5 %); other sources 1.0-1.6 % |
| Lost, **executed** roots (registered rule) | 6 / 399 roots (1.5 %): edge 1 / 125, coverage 3 / 163, fixture 2 / 40, teacher 0 / 71 |
| Transitions with a fixture taller than 1.5 cm (rail20 2 cm, wall40 4 cm) | 16 971 / 32 719 (52 %) |

Interpretation:
- Fixture-assisted flips are rare because the fixture pivot is only offered when the teacher's route is "fixture", a face change is still
  needed and no preparation is pending (`scripts/v57/mpc57sd.py:303`). Most fixture contacts come from pushes.
- No `to_edge` transitions were recorded. Edge-source roots start the object 1-4 cm (plus footprint radius) from the edge, so the
  "push to the edge" stage is skipped, and other sources almost never take the edge route.
- Most lost transitions are **unexecuted counterfactual siblings** recorded by `--rank-all`; the teacher already penalises loss
  (COST54 lost = 180) and executed losses are 1.5 % of roots. Losses are concentrated in the edge source.
- The current data do **not** show a higher loss rate for small objects (edge source: 4.7 % for footprint radius < 4 cm, 4.4 % for
  >= 6 cm; per object 1.5-7.6 %, the large wood block 6.8 %). The small-object restriction below is therefore a precaution based on the
  geometry of edge flips (§3.4) and the user's observation in the video, and its effect has to be measured.

## 3. Changes

All rules are geometric (no object, tool or fixture names), drawn from each root's own random stream, and recorded in
`root_XXX.json["phase61"]["variant"]` with `collection_version = "v2"`.

### 3.1 Fixtures no taller than 1.5 cm (requirement 3)

`FIXTURES61` (`scripts/v61/mpc61.py:35`), all 0.30 m long, half-sizes in m:

| Fixture | v1 | v2 |
|---|---|---|
| rail10 (10 x 10 mm) | kept | `[0.15, 0.005, 0.005]` |
| rail15 (15 x 15 mm) | -- | `[0.15, 0.0075, 0.0075]` (replaces rail20, 20 x 20 mm) |
| step8 (60 mm wide x 8 mm) | kept | `[0.15, 0.030, 0.004]` |
| ledge15 (30 mm wide x 15 mm) | -- | `[0.15, 0.015, 0.0075]` (replaces wall40, 10 x 40 mm) |
| none | 5 % of roots | 5 % of roots |

A unit test asserts `2 * half[2] <= 0.015` for every fixture.

### 3.2 More fixture-contact flips (requirement 1)

- Source mix (base, before steering): **fixture 0.15 -> 0.30**; the orchestrator's composition steering keeps working within its bounds.
- Fixture source placement: gap between the object's footprint circle and the fixture **0.5-2 cm** (v1: 1-3 cm).
- Candidate pool, collection only (`--pool-rare`): when the object is seated against the fixture (`d_now.step_gap < 1 cm`), add
  **4 fixture-pivot (`hpivot`) candidates** at every decision regardless of the route or whether a face change is still needed; when
  1-10 cm, add **2 push-into-fixture (`seat`) candidates**. These are proposals only; the teacher still selects by simulated outcome.
  (The first draft used 4 cm for `hpivot`; in the smoke test every such candidate failed with `not_seated`, because the primitive needs
  a gap below 8 mm.) Added candidates are marked `branch.src = v2_hpivot / v2_seat / v2_to_edge`; `to_edge` is recorded as family
  `slide` with tag `to_edge`.

### 3.3 Fewer objects off the table (requirement 2)

- Object size class from the smallest planar width of the object's convex hull at the start orientation (`min_width`, close to
  `min(foot)` of the rest pose): *large* >= 7.0 cm; *medium* 5.5-7.0 cm; *small* < 5.5 cm. The pool rule of §3.4 uses the width at the
  current orientation.
- **Small**: no edge source (redrawn as fixture source); in every source the start COM is at least footprint radius + 6 cm from the edge.
- **Medium**: edge-source start COM footprint radius + 3-6 cm from the edge (v1: 1-4 cm).
- **Large**: as §3.4.
- Lost counterfactual siblings stay in the data (the models need examples of loss); the aim is to reduce exposure, not to delete
  negative outcomes after the fact.

### 3.4 More large-object edge flips (requirement 4)

Geometry: to lift an overhanging corner, the tool needs roughly 2 cm of exposed corner while the COM stays about 1.5 cm inside the
edge, i.e. half the smaller footprint extent >= 3.5 cm -> `min(foot) >= 7 cm`, the "large" threshold above.

- Source mix (base): **edge 0.36 -> 0.30**, applied to large objects only (small and medium follow §3.3).
- Edge source, large objects, two start modes (50 % each): *at the edge* (v1: COM radius + 1-4 cm from the edge) and **edge preparation**
  (COM radius + 6-12 cm from the edge), so that push-to-edge transitions followed by the flip are recorded.
- Candidate pool, collection only: for large objects within 12 cm of the edge, add **3 push-to-edge (`to_edge`) candidates** per decision
  (in addition to the v1 `eflip5` = 5).

Resulting base source mix: teacher 0.15, fixture 0.30, edge 0.30 (large objects; otherwise redrawn as fixture), coverage 0.25.

## 4. Success criteria

Measured on the first 20 000 v2 transitions per machine against the v1 numbers in §2. These are decision criteria, not targets to tune the
data toward.

| Metric | v1 (§2) | v2 criterion |
|---|---|---|
| Fixture height | 52 % of transitions above 1.5 cm | 0 % (asserted) |
| Face change with fixture contact | 3.6 % | >= 8 % |
| `hpivot` share | 1.6 % | >= 6 % |
| `to_edge` transitions, large objects | 0 | >= 3 % of large-object transitions |
| Edge flip with face change, large objects | measured at switch | not lower than v1 |
| Lost, all transitions (approx.) | 2.4 % | <= 1.5 % |
| Lost, edge source (approx.) | 4.5 % | <= 2.5 % |
| Lost, executed roots | 1.5 % | <= 1 % |
| Face change, all transitions | 13.7 % | not lower than v1 |

If a criterion is not met, the shortfall is reported; the realised composition is published, not assumed.

## 5. Implementation and roll-out

**Done on the workstation (11:31):** code in `scripts/v61/mpc61.py` (`FIXTURES61`, `V2`, `min_width`, `size_class`, `draw_variant`,
`install_pool_v2`) and `scripts/v61/collect61.py` (`SOURCES0`, layers); unit test `scripts/v61/test_v2_61.py` (10 objects x 60 roots x
4 sources: fixture heights, size classes, small objects never edge source and >= 6 cm from the edge, edge-mode distances, determinism,
version; passed); smoke tests of 7 roots (results/phase_6_1/smoke_v2*, in the worktree ../om_v2): all completed, no loss, v2 fields
recorded, `hpivot` prepared when seated (3 / 4), `to_edge` prepared in some states. Control: sources teacher 0.15 / fixture 0.30 /
edge 0.30 / coverage 0.25. Orchestrator restarted with `P61_MAX_LAYER=3000` (D26).

**Laptop (to do):** stop the orchestrator, `git pull`, set the same `sources` in results/phase_6_1/control.json, restart with its own
root base (`P61_ROOT_BASE=10000 P61_MAX_LAYER=<its cap> bash scripts/v61/orch61.sh start`).

Original plan:

1. Implement §3 in `scripts/v61/mpc61.py` (variant, fixtures, size class) and in its `--pool-rare` pool hook; update `SOURCES0` in
   `scripts/v61/collect61.py` and `control_workstation.json`. Leave `scripts/v57/mpc57sd.py` unedited (wrapped as in v1).
2. Tests: fixture heights; size class from `foot`; small objects never edge source and >= 6 cm from the edge; variant determinism per
   (cell, task, root, source); `collection_version` recorded.
3. Smoke test on 2 cells (one small, one large object); check frames for fixture height and edge placement; kill a job and resume.
4. Switch **both machines at the same time** (git pull, then restart the orchestrators). The running v1 units must not import changing
   code: stop the orchestrator, let running workers finish, then restart. Finished roots are never re-run, because their root file exists.
5. v1 data are kept unchanged and labelled by `collection_version` (absent = v1). Default for training: use both and report a v2-only
   ablation. Whether v1 transitions with fixtures taller than 1.5 cm stay in the training set is an open decision for the user.
6. Record the switch time and commit in DECISIONS_61 (D25), RUN_LOG_61 and the handoff; re-measure §4 after 20 000 v2 transitions.

## 6. Open points

- The size thresholds (7.0 / 5.5 cm) follow from the edge-flip geometry, not from measured loss rates; revisit after §4.
- Whether the extra `hpivot` / `to_edge` candidates mainly raise those families' counts, or also raise realised face changes, is unknown
  until measured.
- Laptop data (roots 10000-49999) were not analysed here; the same script (`scripts/v61/stats_fx61.py`) should be run there.
- Observed in the smoke tests and v1 data, not caused by v2: the apple grasp g0 with the Lego Duplo fails most tool poses
  (`no_tool_pose`); 39 % of v1 edge-source roots (103 / 261) found no valid goal (NO_GOAL / NO_GOAL_RULE), mostly because the start is
  at the edge.

## 7. Measured v2 composition (2026-11-28 18:30, workstation, `python scripts/v61/stats_fx61.py --versions-only`)

v1 = roots issued before 11:31 (50 621 transitions); v2 = after (274 475 transitions). Same definitions as §2 (lost = approximation;
executed-root loss = registered rule).

| Metric | v1 | v2 | Criterion | Met? |
|---|---|---|---|---|
| Fixture taller than 1.5 cm | 51.5 % | 0.0 % | 0 % | yes |
| Face change with fixture contact | 3.5 % | 4.9 % | >= 8 % | no |
| `hpivot` share | 1.5 % | 2.9 % | >= 6 % | no |
| `to_edge` (v2-added), large objects | 0 | 1.9 % of 131 736 | >= 3 % | no |
| Lost, all transitions (approx.) | 2.28 % | 1.86 % | <= 1.5 % | no (improved) |
| Lost, edge source (approx.) | 4.30 % (n = 16 301) | 4.75 % (n = 50 742) | <= 2.5 % | no (worse) |
| Lost, executed roots | 7 / 584 (1.20 %) | 45 / 5 165 (0.87 %) | <= 1 % | yes |
| Face change, all transitions | 13.1 % | 13.7 % | not lower | yes |
| Roots without a valid goal (NO_GOAL / NO_GOAL_RULE) | 161 / 746 (21.6 %) | 979 / 6 191 (15.8 %) | -- | improved |

v2-added candidates recorded: 3 499 `hpivot`, 4 800 `seat`, 2 583 `to_edge`. Executed edge-source losses in v2 by start mode: at the edge
4 / 186, medium 5 / 231, edge preparation 1 / 226. The v1 numbers mix the first hour of all cells (layer 100) while v2 covers layers
100-500; the comparison is not matched by cell.
