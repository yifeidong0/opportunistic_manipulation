# Phase 3.10 — Claude Code execution plan

Status: **planned; handed off for Claude Code execution**. Prepared by Codex on 2026-11-16. The user explicitly stopped Codex experiments and requested completion of the two Markdown deliverables only. Claude Code should begin a fresh **at least 12-hour active research window when execution starts**, not use the earlier document-preparation timestamp as experiment time. Work is resumable and may pause on machine shutdown; record active work and wall time separately. Routine implementation and experiments are authorized without clarification questions. Respect any subsequent user stop instruction immediately.

The companion document is [the five-page paper sketch](paper/PAPER_SKETCH_310.md). This plan is the execution contract; the sketch is the human-readable scientific argument. Neither is evidence of completed Phase 3.10 experiments.

## Handoff: exact starting state

- Phase 3.9 is closed. Read `docs/cross_effector_wm_3_9/HANDOFF_39.md`, `RESULTS_39.md`, and its geometry erratum before touching experiments.
- Codex installed `skills/embodied-ai-paper-writer/`, added the repository writing instructions, and prepared these documents. No new Phase 3.10 algorithm, trained model, or completed evaluation is being handed over.
- A two-trial corrected-geometry historical-controller preflight was briefly launched as `bdex-p310_preflight_anchor.service`, then explicitly stopped at the user's request. No Phase 3.10 unit remained running after the stop. Its log is `results/logs/p310_preflight_anchor.log`; inspect any partial outputs and do not count startup warnings or interrupted trials as results.
- Recheck running processes and resources on takeover. Do not restart historical queues or assume another agent's work is idle. Do not change `jobs/p38_play_full.txt`, which had a pre-existing user modification.
- Use `opman` (`/home/yif/miniconda3/envs/opman/bin/python`), `PYTHONPATH=src`, and Phase 3.10 output paths. Read `AGENTS.md` before implementation.

## Objectives and interpretation

Close the learned controller–simulator planning gap, improve stable support-face changes, and reduce world-model physical prediction error. Oracle-level learned control and 100% face-change success are research targets, not promised results. A finite-candidate simulator planner is a privileged comparator, not a mathematical upper bound on all controllers.

Phase 3.9 completed on 2026-11-14. Preserve its plans, frozen controllers, records, published artifacts and geometry erratum. The user corrected the new work to Phase 3.10 before any new experiment started. Previously evaluated LOCKED39 is no longer untouched. Historical hull-physics results must not be mixed with corrected-decomposition results.

## Preflight and preservation

- Repository contains extensive user-owned artifacts and one pre-existing tracked modification to `jobs/p38_play_full.txt`; do not clean, reset or rewrite them.
- Existing 3.9 reported no running jobs; host processes include Claude, Chrome and VS Code. Leave those processes alone. Check actual worker commands before starting experiments.
- Host resources: 32 GB RAM, 8 GB RTX 3080 Laptop, approximately 17 GB disk free. Initially use at most two simulator workers, one GPU training job, one renderer; never overlap geometry decomposition and training/rendering until peak usage is measured. Maintain at least 10 GB available RAM, 2 GB free VRAM for training, and 5 GB free disk. Reduce concurrency dynamically; never solve pressure by killing unrelated apps.
- Use existing `scripts/guard` controls where compatible. Outputs and jobs are atomic, resumable, versioned and skip complete records only after provenance checks.
- Requested writing skill is vendored at `skills/embodied-ai-paper-writer`; read its applicable playbooks before paper drafting. Record source provenance and make repository writing instructions point to it.

## Research sequence

### 0. Diagnose before optimizing

The immediate hypothesis is **decision-relevant model error and candidate/executor mismatch**, not simply insufficient play volume. Prior phases showed that enlarging data or adding L2 does not automatically improve face changes. Reproduce the failure decomposition on corrected geometry rather than treating historical counts as universal constants.

For each failed development episode, save a same-state candidate audit and assign the earliest supported cause: (i) no feasible useful proposal, (ii) useful proposal filtered or pruned, (iii) prediction/ranking error, (iv) navigation/contact execution failure, or (v) correct face change followed by failed settling/yaw/position refinement. Include ambiguous/unclassified cases rather than forcing a diagnosis.

Maintain three separately named privileged baselines: **oracle-rank** replaces WM candidate predictions at the same decision state; **oracle-search** additionally expands primitive sequences/parameters under a declared budget; **oracle-execute** is a diagnostic that isolates execution feasibility, not a deployable learned method. Do not use a more powerful oracle's performance to claim a same-pool ranking deficit. Restore the original scene before every candidate and before executing the chosen action.

### A. Establish corrected physical and evaluation contracts

1. Audit textured scan visuals separately from convex-decomposed collision geometry. Verify hollow openings with collision probes, not images alone. Single convex hull fallback must be explicit and flagged, never silently accepted as a cavity-preserving asset.
2. Audit robot reach, real tabletop extent, legacy radius-based object-loss checks and collision guards. Table-edge behavior requires a real, reachable physical table edge. Do not relabel the old workspace boundary as a table edge. Introduce a declared finite tabletop scene only if needed, identically across comparisons.
3. Keep rigid attachment for primary experiments; vary the selected grasp transform freely across episodes. Synthesize diverse SO(3) grasps from surface contact pairs with jaw-width, finger clearance and antipodal/contact-quality checks. Rank and retain top-k with pose diversity. Separate geometric grasp plausibility from physically tested retention stability.
4. Multiple usable contact patches per mounted tool must be retained (e.g. both hammer ends). Proposals use full transformed tool geometry and gripper clearance, not one hard-coded tool tip.
5. Audit largest historical benchmark (FULL38: 1033 entries; catalogs up to 47 tools/36 targets) versus FULL39 (521 entries, 20 core tools). Construct an additive maximum-library corrected-geometry manifest with stratified smoke/dev and a new frozen holdout. Distinguish instance counts from categories; enumerate usable assets and exclusion reasons. Split by roots/episodes and held-out tool–object combinations; keep training states and candidate labels out of holdout.

### B. Improve contact repertoire and privileged planning

Implement and test three routes: direct tabletop pivot; approach/seat against low fixture then pivot; controlled transport to a table edge, partial overhang, supported flip and recovery/settle. Preserve no-fixture and 0–10 mm fixture conditions.

Edge route guards include support polygon/COM margin, bounded overhang, velocity toward edge, available opposing tool contact, IK, full-tool collision sweep and remaining time. Abort and recover inward on support/contact loss; prohibit uncontrolled outward pushes. Falling off the table is failure even if the goal orientation is crossed transiently. Success requires settled supported pose for the unchanged dwell interval. Do not reduce success tolerance to obtain 100%.

Use an exact-state simulator ranking ablation with restore verification (object, robot, mounted tool, velocities and RNG). Report simulator calls/time. Extend oracle search with multi-primitive preparation and bounded parameter optimization only in a separately named stronger-oracle arm; keep the same-pool oracle to diagnose the learned ranking gap. If an oracle still fails, inspect support/approach/repertoire/geometry before retraining a larger model.

### C. Data acquisition and world-model learning

Collect corrected-geometry dual-graph play with diverse roots, object faces, fixture-leaning and safely supported edge states. Charge reset validation and every candidate rollout to the collection budget. Synthetic roots have a provenance flag and are compared with physically reached roots. Include successful transitions, matched failures and MPC on-policy states; store complete contact establishment–rotation–release sequences.

At each selected training root, simulate the same candidate set deployed by the planner. Store initial state, geometry/grasp context, primitive parameters, contact mode, duration, intermediate/endpoint physical states and termination. These provide counterfactual same-state supervision without a task-success head. Sample multiple hindsight geometric goals from training states for a ranking-consistency loss derived from predicted physical outcomes; label this supervision and keep held-out goals separate.

L1 predicts short-step dynamics. L2 predicts a distribution over post-primitive physical states and duration/contact termination under the identical feedback executor. Train geometry-conditioned ensemble means with robust physical-state loss, calibrated residual uncertainty, rotation-aware losses and balanced mode transitions. Compare against ordinary endpoint regression; use candidate-ranking consistency to preserve rare decisive outcomes. Consider mixtures for slip/pivot multimodality only after diagnosing mean collapse. Do not replace physical dynamics with task success classification.

#### Explicit two-graph collection contract

The fine graph stores physically instantiated state nodes and short-action edges. Each node includes a full simulator checkpoint, contact/support descriptors, context hash and parent/root provenance. The macro graph groups states by support face, contact mode and relative tool–object–fixture geometry; its edges are **observed complete primitive executions**, with conditional physical-state distributions learned from those executions. Hand-designed mode names are allowed, but do not describe a manually drawn state machine as an entirely learned graph. A graph edge does not imply feasibility for every continuous state in its mode.

Use global graph-indexed diverse resets, not just local best-child continuation. Starting from root A, expand several candidate actions into B/C/D/E and retain all valid outcomes; the next root may be an older node X from a different support/contact region, not necessarily the best of B/C/D/E. Sample from a normalized mixture of uniform nodes, underexplored mode boundaries, matched success/failure neighborhoods, calibrated model disagreement and on-policy states. Bound each component, cap repeat visits and deduplicate nearly identical nodes. High uncertainty alone must not monopolize collection with numerical failures.

Start with an explicitly logged, tunable development mixture; retain uniform continuation and local best-child as controls. Charge all branch simulation, unsuccessful attempts and root settling. Bootstrap useful transitions with the same bounded contact executor used at deployment. Add roots near fixtures, on different support faces, and in supported edge-balanced states; validate no interpenetration, plausible velocity and support contacts. Separate arbitrary initialized states from states connected by physical action sequences. Test deployment from ordinary stable starts even when training includes unstable roots.

Save executor version/hash, control rates, primitive arguments, start/end state, intermediate states, measured contact pairs/forces, stop reason, actual duration and settling duration. L2 input must include navigation/termination budgets and executor-relevant state. A controller version change invalidates the assumption that old macro labels describe the current action. Recollect or explicitly condition on version; never silently mix incompatible labels.

#### Prediction and training contract

Both L1 and L2 consume geometry encodings of tool, object and fixture, metric scale, relative poses and the full gripper-to-tool transform. Use shared or separately trained PointNet-style encoders with point clouds/normals and explicit frame conventions; include physical parameters when observed, otherwise uncertainty/history rather than privileged test values. Tool/object IDs are metadata for splitting and analysis, **not learned identity embeddings**. Report parameter counts and geometry encoder training status.

L1 predicts object/tool-relevant physical state changes and contact state over the controller's actual time increment. L2 predicts post-primitive pose, velocity, support/contact state, duration and termination; it must also predict intermediate key states or a path envelope when used to assess collisions/support loss. Endpoint safety cannot certify a safe path. In rigid attachment, omit tool-in-gripper slip/drop heads; keep object–tool contact loss, object support slip and object fall labels.

Normalize position/velocity units using training statistics; use geodesic SO(3) error or consistent rotation-vector targets. Split by root lineage/episode and asset combinations before windowing; matched branches and temporal neighbors remain in the same split. Balance rare modes without discarding ordinary transitions. Ensemble bootstrap at root level; calibrate on validation roots, not the final evaluation suite.

Counterfactual ranking supervision is an **optional ablation**, not a substitute for physical-state prediction. Compute costs from actual simulated physical endpoints and multiple hindsight geometric goals, then train predicted physical outcomes to preserve cost ordering. Do not train a task-success classifier or a separate opaque goal ranker and call it a task-agnostic WM. Log goal distribution and test whether improvements generalize beyond training goal directions.

Ablate a robust ensemble MLP against a conditional diffusion macro model only after the shared state/action interface passes tests. Use identical data/splits/output states, report inference samples/latency/parameters and model-selection budget. Prioritize a calibrated ensemble under the 8 GB GPU constraint; a diffusion model is not presumed superior. Preserve multimodal samples through planning instead of averaging opposing pivot outcomes into an impossible mean pose.

Evaluation uses identical root/context holdouts for L1 and L2, both recorded-action and online-feasible imagined-action rollouts clearly labelled. Report position/rotation error by horizon/mode, support-face confusion, contact-transition error, calibration, same-state ranking regret/top-k recall, rare-pivot recall and multi-primitive composition error. Mean prediction error and control success are separate outcomes.

### D. Hierarchical MPC and ablations

Keep MPC36 candidate density, strict IK/workspace/full-tool collision filtering, orientation-first staging, short execution/replanning, risk/time/tabu costs and bounded navigation as the anchor. Use L2 for longer contact routes, avoid unconditional top-2 pruning, and preserve physically diverse high-uncertainty candidates within a bounded budget. Compare goal progress against the anchor using consistent horizons/units. Calibrate risk from held-out physical errors; evaluate gate changes closed-loop, not just offline score sweeps.

#### Deployable planning loop

1. Observe poses/velocities, contact state and remaining time. Encode geometry and the selected frozen grasp. Identify support face with hysteresis; do not confuse transient tilting with stable face change.
2. Set the staged objective: orientation first, then full pose; start from the historical 0.8× orientation tolerance switch and 1.5× return hysteresis, verify units and freeze tuned values before holdout. After tipping: settle → support re-identification → yaw refinement → position refinement, with continued orientation checks.
3. Generate the historical MPC36 dense candidates plus eligible table/fixture/edge primitive routes. Preserve the historical extra-proposal mechanism (up to 232 proposals before filtering, 24 WM candidates where supported by the audited configuration). Record actual counts at every gate rather than assume these settings are active.
4. Apply IK waypoint walk, workspace bounds, full mounted-tool and gripper sweeps, contact-entry guards and finite-table support checks. Thin-tool insertion needs collision-validated clearance; do not use a hollow visual mesh to justify hull-physics insertion.
5. Search a bounded macro beam over contact modes with L2. Begin with depth 2, then compare depths 3/4 only when composition error is acceptable. Include a stop/replan option and paths with temporarily worse goal error. Carry per-ensemble-member trajectories consistently rather than resampling the model at every macro step.
6. Preserve an anchor proposal, family-diverse candidates and a limited uncertainty-reserve alongside L2's preferred route. Refine first actions using L1. Compare against a longer-horizon flat L1 planner under both equal candidate/simulator budgets and equal wall-clock budgets where feasible.
7. Score normalized orientation/position progress, actual duration, pathwise object-loss/support risk and prediction uncertainty. Avoid adding L1 and L2 endpoint costs from different horizons as if they measured the same event. Use a common terminal horizon/subgoal interpretation and record every cost term.
8. Execute only the first bounded segment. Free-space navigation has an accumulated budget that does not reset on candidate switching. During contact, regulate normal interaction, advance rotation only with measured progress, detect support slip/contact loss, recover or abort promptly, then replan from observation.

Fixture assistance is not mandatory: the planner chooses direct table pivot, fixture seating/pivot, or edge preparation based on predicted feasibility and risk. Near an edge, use a stable-support margin before/after the maneuver and contact-wrench/controlled-pivot checks during intentional tipping; requiring the COM to remain strictly inside the original support polygon throughout would forbid the desired flip. All guards are heuristics unless formally established otherwise—do not call them safety guarantees.

#### Tool and grasp selection protocol

Separate (a) **opportunistic manipulation with a supplied held tool/grasp**, which permits no mid-episode regrasp, from (b) **offline tool/grasp selection** and (c) optional fixture-layout selection. Report all separately. Compare universal fixed configuration, object-category-specific selection, and per-scene geometry-conditioned selection. Select universal/category choices on training/development tasks only. For scene selection, use learned predictions without simulator lookahead; simulator-selected configurations are an explicit privileged baseline. Charge configuration-search compute, retain unseen-tool and unseen-object strata, and distinguish grasp synthesis feasibility from physical grasp retention validation.

Required matched comparisons:

1. Ours vs same architecture with WM predictions replaced by SAPIEN rollout (privileged same-pool oracle).
2. With vs without L2/macro long-horizon planning, identical primitive/executor/data/geometry and reported compute budgets.
3. With vs without dual-graph targeted collection at matched charged ticks and training size.
4. With vs without candidate-ranking consistency supervision.
5. With vs without contact feedback; fixture/table pivot/edge route removal.
6. Diverse top-k grasps vs historical bank; multi-patch vs single-patch tool affordance.
7. Rigid attachment vs physically grasped retention on a bounded matched subset, with slip/drop reporting and no conflation with object-table slip.
8. Bare closed gripper and fixture/no-fixture controls; held-object fixed configuration vs tool/grasp selection on shared task panels.

First run stratified smoke, then approximately one-third development scale, then largest feasible frozen benchmark for promoted configurations and strongest baselines. Use at least two evaluation seeds for final conclusions and paired trial-clustered intervals. No optional stopping based on favorable significance. Report complete and partial denominators.

The first smoke panel uses six tools × four diverse grasps × six object categories, each with no fixture and a low-fixture condition. This is 288 tool/grasp/category/fixture cells before adding task/seed repetitions; do not claim that count as completed trials. Use face-change, yaw-only, position and joint-pose tasks in a stratified design and report exact counts. Make the one-third stage a split of the audited full manifest, not a convenience subset of easy tools. A new seed of a previously tuned asset pair is not evidence of unseen-geometry generalization.

Promotion gates are diagnostic, not permission to hide failed models. Gate A: deterministic-enough restore and safe geometry/contact smoke. Gate B: improved same-state candidate ranking and usable oracle face transitions on development roots. Gate C: closed-loop face-change improvement without material object-loss regression against the corrected-geometry anchor on the one-third panel. Gate D: freeze selected checkpoints/configurations and evaluate the untouched panel. If C fails, report the failure and continue targeted development; do not repeatedly inspect D until a winner appears. Predeclare the safety noninferiority margin and primary success contrast before running C.

Prioritize full-suite arms `anchor39_decomp`, `flat310`, `ours310`, and `oracle_rank310`; run `oracle_search310` and the costly physical-grasp/diffusion/component ablations on declared stratified subsets if necessary. Names are proposed, not existing controller registry keys. Implement and test their registry/CLI before placing jobs in a queue. Maintain shared candidate banks and paired initial states for the causal L2 ablation; preserve separately the historically frozen anchor even when its candidate bank differs.

Research target: within 5 percentage points of same-pool oracle on face tasks with paired uncertainty, while improving the corrected-geometry historical anchor. Report oracle gap closure `(ours - anchor)/(oracle - anchor)` only when denominator is positive. Stronger oracle targets progressive gains toward 100%; retain every failure and classify it.

## Deliverables and evidence

- Ledger/results/handoff: `docs/cross_effector_wm_3_10/{RUN_LOG,RESULTS,HANDOFF}_310.md`.
- Code: additive `scripts/v310/` and `src/opportunistic_play/phase310/` modules; narrow shared hooks with regression checks when necessary.
- Data/models/eval: `results/phase_3_10/{data,models,eval,analysis,logs}`.
- Videos: `results/phase_3_10/videos/`, discoverable from `interesting_results/310/` with links instead of duplicate large files.
- (1) At least 30-minute 3×3 ours rollout mosaic; (2) at least 20-minute diverse play/dual-graph documentary; (3) at least 20-minute measured WM-vs-simulator prediction video with error/horizon overlays; (4) same-start side-by-side ours, historical anchor, no-L2 and oracle for dozens of scenarios. Show failures as well as successes; count unique simulated time and disclose any replay/slowdown. Never loop clips to manufacture evidence.
- Rendering: textured visual mesh, visible concavity, collision overlay where appropriate; record asset IDs, controllers, checkpoints, scene/seed, geometry mode and measured outcomes. Stream encoding, inspect sampled frames and verify duration with ffprobe.
- Five-page paper sketch: `docs/cross_effector_wm_3_10/paper/PAPER_SKETCH_310.md`. A Markdown draft with a five-page layout budget is supplied; actual pagination is unverified. During Claude execution, maintain this source and produce a compiled five-page PDF if the toolchain is available. Preserve the user's title/outline, three contributions, task-agnostic two-level method, hypotheses, baselines/ablations, limitations, sim-to-real and verified references. New findings remain TBD until measured. Separate future retrieval/Phase 4 scope from current evidence.

## Reproducibility and bounded execution

Each run record must include command, code/content hashes (including dirty working-tree changes), catalog/manifest hashes, physics geometry mode, table extent, fixture height, attachment mode, executor version, model paths/hashes, seed, start/end timestamps, exit status and exact expected/completed trial IDs. Write partial records separately and atomically rename completed records. A process exiting is not proof its requested trials finished. Existing `scripts/guard/queue.py` completion bookkeeping must be audited before reuse; validate outputs and nonzero exit codes explicitly.

Checkpoint every collection shard, training epoch and evaluation trial. On interruption, terminate only this phase's named jobs, preserve partial files and write a resume command. Start conservatively with one simulation worker; add another after observing RAM. One training job and one renderer are maximums, not permission to run all workloads concurrently. Recheck available RAM, free disk and VRAM before each job. With only about 17 GB free initially, project data/video sizes before launch and stream compressed outputs; do not delete older artifacts or kill Chrome. Stop new scheduling below the stated reserves and record the storage limitation.

The following is an existing historical-runner **preflight command**, not an implementation of ours310; use a new run name on restart and verify interrupted output handling:

```bash
scripts/guard/launch.sh p310_preflight_anchor_resume 4G -- env OPLAY_MANIFEST=docs/cross_effector_wm_3_9/MANIFEST_39_full.json OPLAY_CATALOG=docs/cross_effector_wm_3_9/CATALOG_39.json OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OPLAY_OBJ_COLLISION=decomp OPLAY_DEVICE=cpu python scripts/v38/eval38.py --ctrl ours39 --seed 0 --ids c39_trtr_none_rot_03 c39_trtr_none_rot_05 --out results/phase_3_10/eval/preflight/ours39
```

Useful implementation entry points: `envs/cube_scene.py` (actual table and object collision/rendering), `objdecomp.py` (cached parts), `phase35/env35.py` (rigid mounting), `phase38/prims38.py` and `exec38.py` (primitive preparation/execution), `planning/mpc38.py` (macro selection/oracle), `scripts/v38/eval38.py` (hybrid anchor evaluation), and `scripts/v39/play39.py` (catalog/context collection integration), all under their existing source/script roots. Inspect before modifying. In particular, the old 0.42 m workspace bound is not the physical edge of the historical 2 m-wide tabletop.

## Related-work and baseline obligations

Use the verified references in the companion sketch as starting points, then read full papers and official implementations before claiming a faithful reproduction. Prioritize: a flat task-agnostic WM planner motivated by DINO-WM; a skill/macro dynamics planner motivated by SkiMo; multiscale planning motivated by HWM/H-JEPA; and play-policy proposal/diffusion comparisons motivated by PlayPolicy. A structured-state, geometry-conditioned adaptation is **not** an official reproduction of a visual or tactile method. Label it “inspired adaptation,” state the changed observation/action/data assumptions, and report compute. Do not claim SOTA performance from internal historical comparisons.

Extrinsic contact-mode feedback and macro world models individually predate this work. The candidate contribution is the coupling of geometry-conditioned dual-graph acquisition, executor-aligned physical macro dynamics and decision-relevant hierarchical planning across held-object/grasp configurations. Validate the interaction, not merely the presence of each component. PlayWorld, GROW2, CMGMP, HiDex and Manipulation with Shared Grasping remain a literature-verification queue; resolve exact papers and claims before citing them. Avoid confusing the visual-planning H-JEPA paper with unrelated repositories bearing the same acronym.

## Schedule and adaptation

0–2 h: audit, plan, skill/paper scaffolding, simulator/render smoke, benchmark and geometric contracts.
2–5 h: oracle/repertoire probes, safe edge primitive, grasps and counterfactual collection.
5–8 h: train/evaluate L1/L2, ranker losses and calibration; iterate on diagnosed errors.
8–12+ h: promoted controls/ablations, larger suite, multi-seed replication, video generation and paper updates. Video queues can run after training under the same memory/disk limits.

If a gate fails, use remaining time on a targeted diagnostic and corrected retry; do not spend it re-running identical failures. If compute or machine availability prevents full scope, preserve resume commands and explicitly report outstanding work. Do not mark this research goal complete merely because 12 hours elapsed.
