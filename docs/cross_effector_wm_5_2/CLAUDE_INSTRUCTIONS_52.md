# Phase 5.2 — Staged rare-transition coverage for extrinsic-dexterity play

Status: execution specification; no Phase 5.2 result is claimed by this document.  
Created: 2026-11-24.  
Execution agent: Claude Code. Start immediately after reading this file and continue autonomously through the registered gates. Do not wait for another planning round.  
Target completion: **about 8 hours after launch**, with a reasonable range of **6–12 hours** depending on primitive repair and ensemble convergence. Publish a useful partial report at every gate so the run remains recoverable if interrupted.

## 1. Objective

Phase 5.2 asks whether a staged, geometry-derived play collector can cover substantially more **orientation changes, support-face changes, contact modes, and useful actions** than uniform play and the strongest Phase 3 and Phase 5.1 collectors—and whether this improvement transfers to an ensemble world model and closed-loop MPC.

The phase retains one fixed physical system:

- target object: `036_wood_block`, the approximately 1:1:2.26 long box;
- held tool: `ycb:043_phillips_screwdriver`;
- frozen grasp: `043_phillips_screwdriver:g0` with rigid attachment;
- one 8 mm step fixture with fixed geometry and a newly registered pose;
- one finite table with a physical edge;
- fixed decomposed collision and physics copied from `docs/cross_effector_wm_5/ASSETS_5.json`.

Do not expand objects, tools, grasps, fixtures, or physics in this phase. The implementation must nevertheless derive contacts and pivot routes from geometry rather than hard-coding box-specific world coordinates, so the collector can later extend to other objects, tools, and fixtures.

Phase 5.2 has two linked questions:

1. Does staged rare-transition collection improve state and action coverage per charged simulator tick?
2. At matched data volume and model capacity, does the resulting data improve world-model prediction, candidate ranking, and MPC success?

Do not declare the collection successful from a visually broader embedding alone. Promotion requires quantitative rare-transition coverage and a downstream benefit.

## 2. Preserve prior work and isolate outputs

Phase 5, 5.1, and all earlier records are read-only. New work uses only:

```text
docs/cross_effector_wm_5_2/
scripts/v52/
src/opportunistic_play/phase52/
results/phase_5_2/
interesting_results/52/
```

Create before the first experiment:

```text
docs/cross_effector_wm_5_2/REPORT_52.md
docs/cross_effector_wm_5_2/RESULTS_52.md
docs/cross_effector_wm_5_2/RUN_LOG_52.md
docs/cross_effector_wm_5_2/HANDOFF_52.md
results/phase_5_2/registry/
```

Use append-only registries, checkpointed jobs, atomic JSON writes, content-addressed snapshots, and resumable video encoding. Record Git commit, dirty-worktree status, script hashes, environment, assets, seeds, and model configurations. Preserve user changes and do not overwrite or clean earlier artifacts.

### Immediate storage constraint

At planning time the root filesystem had only approximately **2.1 GB free**, RAM had 23 GB available, and the RTX 3080 Laptop GPU had 8 GB VRAM. Recheck these values at launch. Do not delete or recompress prior results and do not terminate unrelated applications.

- Keep at least 1.2 GB free; stop artifact generation before violating the reserve.
- Stream frames directly into H.265/H.264 video; never retain raw frame directories.
- Use compact trajectory shards and deduplicated snapshots.
- Keep checkpoints `best`, `last`, and at most two diagnostic milestones per model.
- If disk blocks the complete video suite, preserve numerical results and the full Ours52 video first, record the block, and render baseline excerpts only as space permits.

## 3. Registered hypotheses

### H1 — Rare physical-state coverage

After a uniform bootstrap, prioritizing table-, fixture-, and table-edge-pivot routes increases orientation coverage, stable support-face coverage, and complete face-change transitions per charged tick relative to matched uniform play, a reproduced Phase 3 graph-guided collector, and the Phase 5.1 coverage-only collector.

### H2 — Action coverage

Geometry-stratified sampling over contact patch, inward load, tangential moment direction, magnitude, duration, and route stage covers more distinct effective state–action neighborhoods while executing fewer near-duplicate pairs.

### H3 — Downstream utility

At matched transition count, split, ensemble architecture, training schedule, MPC proposals, and evaluation roots, data from the staged collector improves held-out prediction of orientation/contact transitions, same-start action ranking, and closed-loop reorientation success.

H1 and H2 can hold while H3 fails. Report that outcome honestly; generic coverage is not automatically useful to MPC.

## 4. Physical layout and fixture correction

Copy the Phase 5 box, tool, grasp, physics, table, and 8 mm fixture geometry. Change only the fixture pose:

- place the fixture on the **interior side of the workspace, away from the table edge**;
- leave sufficient free table between the canonical object start and the fixture for an observable transport/approach stage;
- leave sufficient clearance on both sides for the mounted screwdriver and gripper;
- orient the fixture so fixture-assisted pivoting is physically distinct from table-edge pivoting; do not place the long fixture parallel and adjacent to the table edge as in the previous layout;
- keep table-pivot, fixture-pivot, and edge-pivot workspaces separable and simultaneously reachable.

Determine the exact pose from table dimensions, object footprint, mounted-tool sweep, and robot reachability. Register the pose and clearance values before comparing collectors. Render a top and oblique validation image with coordinate axes and measured distances. Smoke-test collision validity and IK for all three routes.

Every compared collector must run in this same new layout. Historical Phase 3/5.1 numbers may appear as contextual references only; they are not fair matched baselines because the fixture pose and primitive library differ.

## 5. General geometry-derived interaction representation

Do not encode rules such as “push the box at world +x.” Derive each proposal from:

```text
object mesh and current pose
  → support polygon and current support face
  → exposed faces, edges, corners, and local surface frames
  → table support plane and finite table boundary
  → fixture top/side surfaces and candidate fixture contact lines
  → candidate pivot axes
  → collision-valid screwdriver affordance patches
  → reachable pre-contact and contact poses
```

Store contact locations as mesh/patch identifiers plus local coordinates. For each candidate pivot, estimate the moment arm about its proposed pivot axis and use it in proposal filtering and metadata. The moment estimate is a proposal feature, not a success label.

### Force/control semantics

The simulator is position/impedance controlled. Do not label commanded displacement as commanded force. Record:

- commanded Cartesian displacement/velocity/impedance or controller target;
- measured normal force, tangential force, impulse, and contact pair;
- object translation, rotation, angular velocity, support margin, and pivot-axis consistency.

Sample actions with an inward component that establishes contact and a tangential/arc component that creates torque:

```math
f = f_n n_{\mathrm{inward}} + f_t t_{\mathrm{pivot}}.
```

Purely inward actions are retained as matched no-rotation controls, not used as the only pivot proposal. Prefer upper-edge/upper-side contacts when they provide a larger moment arm, while retaining bounded lower-side, face-interior, edge, and corner strata for coverage.

## 6. Ours52 staged collector

### 6.1 Budget

Use **40,000 charged simulator ticks per collector per seed**, five times the Phase 5.1 confirmation budget, with three paired seeds for the final comparison. Charged ticks include reset validation, navigation, contact acquisition, primitive execution, recovery, release, and settling. If smoke tests show this budget exceeds storage, reduce stored observation frequency—not charged simulation or the registered comparison budget.

### 6.2 Stage A: uniform bootstrap, first 20%

For ticks `[0, 8,000)`, use the matched U52 uniform collector:

- uniformly choose among eligible canonical/reached sources;
- uniformly sample feasible action families and their registered parameter ranges;
- use the same safety, feasibility, and novelty checks as later stages;
- populate the reachable archive, density estimator, action archive, and contact-mode transition table.

Do not enable rare-route prioritization early. Phase 5.1 showed that density guidance needs an archive before it becomes efficient.

### 6.3 Stage B: rare-transition coverage, remaining 80%

For ticks `[8,000, 40,000]`, start with this probability mixture:

```text
15%  uniform/fresh exploration
15%  generic low-density state–action coverage
70%  extrinsic-dexterity route coverage
      ├─ table pivot
      ├─ fixture pivot
      └─ table-edge pivot
```

Initialize the three route families equally. Every 2,000 charged ticks, adapt their relative weights using a bounded deficit score based on marginal new orientation/contact-mode cells per charged tick, complete route transitions, recent entry failure, and loss risk. No route weight may fall below 15% or exceed 50% of the route bucket. Log all weight updates. Do not use downstream WM/MPC performance to adapt the collector.

The 15% uniform arm remains active to prevent blind spots. The 15% generic coverage arm targets low-density valid states and under-sampled actions but does not construct arbitrary flying states.

### 6.4 Three route programs

Each route is a closed-loop sequence whose stages are individually recorded. Preparation transitions count as data and must not be hidden inside an unlogged executor.

#### Table pivot

```text
select candidate table-support edge
  → acquire an upper-side or upper-edge tool contact
  → establish inward preload
  → apply tangential/arc motion about the support edge
  → maintain contact while measured rotation progresses
  → recover after contact loss or support slip
  → release and verify stable support
```

Include clockwise/counterclockwise axes, several moment arms, short/medium/long contact horizons, and matched low-torque/no-rotation attempts.

#### Fixture pivot

```text
push/transport object toward the fixture
  → verify object–fixture contact
  → seat or align a candidate object edge against the fixture
  → contact the opposite/high object side with the tool
  → rotate while regulating fixture contact and support slip
  → release and verify the new support face
```

The preparation push should usually contact an upper side/edge and point into the object with a component toward the fixture. Stop transport when contact is established; do not continue an open-loop push into the fixture. Include matched failures around fixture gap, contact height, preload, tangential direction, and duration.

#### Table-edge pivot

```text
transport object toward a safe table edge
  → establish controlled overhang within a safety interval
  → verify that the supported footprint remains recoverable
  → contact the exposed/upper region with the tool
  → lift or rotate about the table-edge axis
  → recover onto the table and verify the new support face
```

Reject candidates predicted by geometric guards to exceed the safe overhang interval. Terminate and recover immediately after unexpected slip or excessive downward velocity. Object loss is a measured failure outcome, never a useful coverage gain.

### 6.5 Local transition data versus reachable chains

Maintain two explicitly labeled source classes:

1. **Reached source:** obtained by executing the complete preparation chain from a canonical root.
2. **Constructed pre-pivot source:** directly initialized near a physically valid table/fixture/edge contact to efficiently sample local pivot dynamics.

Constructed sources are useful for world-model supervision but never count as root-reachable. Final collection should allocate at least 60% of route ticks to complete reached chains and at most 40% to constructed/boundary sources. Report both subsets separately. Do not allow direct reset data to create a planning edge.

### 6.6 Novelty and bounded verification

Use a persistent state–action signature containing:

```text
source pose/support/contact-mode cell
route and route stage
object contact patch and local coordinates
tool affordance patch
candidate pivot axis
inward/tangential direction bins
command magnitude/impedance bin
duration class
fixture gap or table overhang bin
executor version
```

Reject exact and near-duplicate proposals before simulation and resample up to a bounded limit. A batch must differ in at least two of contact patch, moment direction, magnitude, duration, or route stage. Save compact metadata for rejected proposals.

Repetition is permitted only in a verification/boundary queue capped at 5% of charged ticks. Repeat high-value transitions to measure multimodality or form matched success/failure siblings. Verification repeats do not increase unique coverage.

## 7. Compared data collectors

All methods use the new fixture pose, identical roots, seeds, primitive executors, action ranges, safety guards, charged-tick accounting, and output schema.

| Label | Definition |
|---|---|
| `U52` | Uniform source, primitive-family, and feasible-parameter sampling throughout the run. |
| `G3R52` | Strongest relevant Phase 3 local graph-guided/new-node continuation selector, reproduced on the Phase 5.2 system. No semantic repair beyond interface adaptation. |
| `Cov51R52` | Phase 5.1 coverage-only selector reproduced on the Phase 5.2 system and budget. |
| `Ours52` | 20% uniform bootstrap followed by uniform + generic coverage + adaptive table/fixture/edge route coverage. |

Run `Ours52-noBootstrap` for one development seed and 20,000 ticks, enabling Stage B from tick zero, to isolate the value of the initial uniform fifth. Optionally run `Ours52-noNovelty` for one seed and 10,000 ticks only if needed to isolate duplicate suppression. Neither ablation belongs to the three-seed main comparison. Do not spend the main budget re-testing Phase 5.1 global connectivity; Phase 5.1 rejected it as the primary collection objective.

Historical Phase 3 and Phase 5.1 archived data receive a separate, clearly marked descriptive analysis. Never pool their unmatched physics/layout metrics into the primary statistical comparison.

## 8. Coverage evaluation

### 8.1 State coverage

Report coverage-versus-charged-ticks and AUC at multiple resolutions, but do not let planar translation dominate the headline metric. Report separately:

- SE(3) pose coverage;
- SO(3) geodesic orientation coverage;
- stable support-face coverage;
- support-face transition matrix;
- table/fixture/edge contact combinations;
- contact-mode coverage: free, contact acquisition, stick, slide, pivot, slip, release, loss;
- complete route-stage transition coverage;
- stable face changes per 1,000 charged ticks;
- root-reachable versus constructed-only coverage;
- transient versus stable coverage.

Use at least one orientation-centric embedding or plot in addition to the global 2D UMAP/PCA. The main qualitative comparison should visibly distinguish support faces and pivot modes rather than only showing positional spread.

### 8.2 Action coverage

Report:

- occupied state–action signature cells and entropy;
- unique signatures per 1,000 charged ticks;
- contact-patch coverage on the object mesh;
- inward/tangential direction coverage;
- magnitude and duration coverage;
- candidate pivot-axis coverage;
- action coverage conditioned on route and support face;
- effective actions that move the object beyond registered translation/rotation thresholds;
- near-duplicate proposal and execution rates;
- no-contact, no-motion, safety-abort, and object-loss rates.

An action is not “effective” merely because it was commanded. Register minimum measured translation/rotation/contact impulse thresholds before comparison.

### 8.3 Rare-transition and route metrics

For each table-, fixture-, and edge-pivot route, report:

```text
attempted
entry-valid
contact-established
pivot-detected
support-face-changed
stable-after-release
object-lost
charged ticks per stable face change
```

Replay hash-selected complete chains continuously from canonical roots, without simulator resets between stages. Report final pose/support divergence and failure stage.

### 8.4 Registered collection decision

Call Ours52 the promoted collector only if, over three paired seeds:

1. orientation/support-transition AUC exceeds U52 and G3R52 by at least 25%;
2. stable face changes per 1,000 ticks exceed both by at least 50%;
3. unique effective action signatures per 1,000 ticks exceed both by at least 20%;
4. object-loss rate is no more than 5 percentage points above the strongest safe baseline;
5. at least two of the three pivot routes yield replayable complete chains.

If a threshold fails, diagnose and make at most one registered repair using smoke/development seeds, then freeze the collector and run confirmation seeds. Do not tune on confirmation. Regardless of this verdict, run the bounded matched-data world-model comparison in §9: a negative downstream result is necessary to distinguish “coverage target failed” from “coverage improved but did not help prediction/control.”

## 9. Ensemble world model

Use an **ensemble MLP**, not a DiT, to isolate the effect of data collection and finish quickly. Start from `src/opportunistic_play/phase5/ens5.py` and the Phase 5 fixed-horizon representation where compatible.

### 9.1 Prediction task

Train an action-conditioned, fixed 40-tick world model. The fixed object/tool/grasp/fixture removes the need for category IDs or geometry encoders in this phase. Inputs must include:

- current object pose/twist and short history;
- tool pose relative to object;
- table-edge and fixture-relative geometry;
- current support/contact state;
- candidate primitive/route-stage and dense action tokens;
- local contact patch, candidate pivot axis, inward/tangential direction, magnitude, and duration.

Targets include the future object pose/twist, support/contact state, measured force proxies, termination/loss flags, and contact-mode sequence or per-anchor labels. Keep the prediction horizon and tokenization identical across datasets.

### 9.2 Fair data comparison

Train separate models on:

```text
WM-U52
WM-G3R52
WM-Cov51R52
WM-Ours52
```

Use identical charged-tick budgets first. Also create a matched-transition-count control by deterministic subsampling to the smallest admitted dataset. Split by canonical root/lineage and pre-contact sibling group; never randomly split adjacent windows from one rollout across train and validation.

Keep model architecture, normalization, optimizer, batch construction, validation set, and training-step rule matched. Training/validation/evaluation sets must be frozen before model comparison.

### 9.3 Capacity matching and convergence

Do not blindly reuse the 8.5 M-parameter Phase 5 ensemble. Run a fast capacity screen on one training dataset with three five-member ensemble candidates:

- small: two or three hidden layers near width 128;
- medium: three hidden layers near width 256;
- Phase 5 reference: three hidden layers at width 512.

The exact output head may require adjusted counts; report total and per-member parameters. Select the smallest capacity whose validation prediction/ranking no longer improves materially with width and whose train–validation gap remains bounded. Freeze that capacity for every data collector. Do not choose capacity using MPC test success.

Save machine-readable and plotted curves for:

- total train and validation loss;
- position and SO(3) geodesic errors;
- contact/support/mode losses;
- rare face-change subset error;
- same-start ranking regret and Spearman correlation;
- ensemble spread versus realized error;
- learning rate and wall time.

Evaluate every fixed interval and save `best` by a registered composite validation metric emphasizing rotation/contact transition and same-start ranking. Train until the validation metric plateaus for a registered patience window. If train loss falls while validation worsens, reduce capacity or regularize; if both remain high and descending, extend training rather than declaring underfit. The report must state whether each model converged, overfit, or remained underfit.

### 9.4 Offline gates

Use one common held-out set containing ordinary motion, no-motion/contact failures, table pivots, fixture pivots, edge pivots, stable face changes, and object losses. Report:

- COM error and SO(3) geodesic error at multiple horizons;
- contact-mode/support classification F1;
- face-change precision/recall and Brier score;
- same-start top-1 regret, Spearman correlation, and best-candidate recall;
- metrics by route and by reached versus constructed source.

Proceed to full MPC only if at least one learned model beats no-motion and the historical ensemble reference on the rare-transition subset or same-start ranking. Otherwise diagnose the dataset/representation/model and make one bounded repair before stopping.

## 10. Downstream MPC evaluation

### 10.1 Keep the controller comparison causal

Use the same receding-horizon planner, proposal pool, executor, cost, roots, goals, and simulator budget for every learned model. Only the training dataset/world-model checkpoint changes.

The fixed proposal pool must include geometry-derived candidates for:

- planar reposition/yaw correction;
- table pivot;
- transport-to-fixture followed by fixture pivot;
- transport-to-edge followed by edge pivot;
- release, settle, and post-tip refinement.

Because a 40-tick L1 model cannot value a long preparation move solely from final orientation error, use one fixed route-stage objective for every method:

```text
reorientation goal
  → decide direct table pivot or fixture/edge route from geometry
  → if preparation is needed, score progress to the registered pre-pivot condition
  → after contact establishment, score predicted rotation/support transition
  → after face change, score settle and pose refinement
```

This stage logic is shared infrastructure, not learned from evaluation outcomes. Report its ablation on a small development panel if it materially changes success.

### 10.2 Proposal/execution oracle gate

Before comparing learned selectors, use privileged simulator rollout to rank the exact same candidate pool. If the simulator selector cannot achieve at least 60% support-face-change success on a 20-root smoke panel, repair candidate/executor coverage before blaming the world model. Freeze proposals and execution after this gate.

### 10.3 Compared controllers

```text
Random candidate selector
WM-U52 + MPC
WM-G3R52 + MPC
WM-Cov51R52 + MPC
WM-Ours52 + MPC
Privileged simulator selector using the same proposals
```

Use 24 paired development roots, then at least 96 untouched paired confirmation roots if the smoke gate passes. Include orientation-only and full-pose reorientation goals, with an adaptive episode limit: short for planar goals and longer for routes requiring transport plus pivot. Freeze limits before confirmation.

Report success, support-face-change success, final rotation/position error, object loss, selected routes, decisions/ticks to success, online candidate regret, and success by route. Use paired bootstrap intervals and paired tests where appropriate. A few qualitative wins do not substitute for paired success-rate evidence.

## 11. Videos and visual evidence

All videos must be accelerated but temporally ordered, labeled, and traceable to transition IDs.

### Required artifacts

1. **Complete accelerated play videos.** For the registered representative seed of U52, G3R52, Cov51R52, and Ours52, include every accepted discovery transition in temporal order. The Ours52 version must include preparation, failures, recovery, and release without cherry-picking. Use aggressive time compression and frame skipping rather than omitting episodes. Overlay charged ticks, route/stage, source origin, support face, contact mode, contact patch, pivot axis, novelty, and measured rotation. Baseline videos may use a lower frame rate/bitrate, but they must remain complete.
2. **Matched collector comparison.** Synchronize excerpts from U52, G3R52, Cov51R52, and Ours52 by charged-tick checkpoints; show orientation/support/contact coverage growing beside the simulator view.
3. **Three-route reel.** Show successful and failed table-, fixture-, and edge-pivot chains, including the full preparation action.
4. **Coverage video.** Animate orientation-centric and action-centric embeddings/heat maps as collection proceeds. Distinguish reached and constructed states.
5. **World-model prediction video.** On held-out identical episodes, show simulator future versus every data-trained ensemble mean and uncertainty, with rotation/position/contact errors.
6. **MPC side-by-side video.** Same root, goal, proposals, and synchronized time for WM-U52, WM-Cov51R52, WM-Ours52, and simulator selector. Include successes and representative failure modes.

Encode directly to final video files. Target under 350 MB for the full Ours52 video and under 800 MB for all Phase 5.2 videos combined unless free disk improves. Include a manifest mapping video segments to run/transition/episode IDs.

## 12. Execution sequence and estimated duration

### Gate 5.2.0 — audit and freeze, 30–45 min

- resource and dirty-worktree audit;
- copy and hash assets/configuration;
- register fixture pose, metrics, budgets, collector definitions, seeds, and stop rules;
- initialize reports and registries.

### Gate 5.2.1 — geometry and primitive smoke, 45–90 min

- validate the interior fixture layout;
- run at least five valid and five intentionally difficult attempts per pivot route;
- inspect complete preparation chains, measured contacts, loss guards, and logging;
- repair only mechanical entry/execution failures.

### Gate 5.2.2 — collector development, 45–75 min

- run one seed at 10,000 ticks for U52, Cov51R52, and Ours52;
- check orientation/action coverage, duplicate rate, route yield, and disk projection;
- permit at most one registered selector repair;
- freeze code and weights.

### Gate 5.2.3 — collection confirmation, 60–120 min

- four collectors × three paired seeds × 40,000 ticks;
- compute curves, paired contrasts, route replay, and coverage visualizations;
- render/stream videos concurrently only within RAM/disk limits.

### Gate 5.2.4 — ensemble capacity and training, 90–180 min

- deterministic chunk extraction and lineage split;
- capacity screen;
- train four matched ensembles with convergence monitoring;
- save curves/checkpoints and offline prediction/ranking tables.

### Gate 5.2.5 — MPC smoke and confirmation, 90–180 min

- oracle proposal gate;
- 24-root development screen;
- 96-root untouched paired confirmation if promoted;
- paired statistics and controller videos.

### Gate 5.2.6 — closeout, 30–60 min

- finalize `REPORT_52.md`, `RESULTS_52.md`, `RUN_LOG_52.md`, and `HANDOFF_52.md`;
- verify manifests, hashes, plots, videos, checkpoints, and provenance;
- state supported, rejected, and unresolved hypotheses separately.

If a job is stopped, the latest registry/checkpoint must make continuation possible without repeating completed episodes.

## 13. Required final answers

The report must answer, with matched quantitative evidence:

1. Does Ours52 visibly and quantitatively cover more orientations, support faces, and contact-mode transitions than Uniform, Phase 3 graph guidance, and Phase 5.1 Coverage-only?
2. Which route contributes the most stable face changes per charged tick, and which contributes the most object loss?
3. Does the first-20% uniform bootstrap help data efficiency relative to enabling rare-route guidance from the start?
4. How much duplicate simulation is avoided, and is the gain caused by proposal stratification or the cache?
5. Are constructed pre-pivot transitions useful to world-model prediction, and do they transfer to root-reachable MPC states?
6. At equal data and model capacity, which collector yields the best rare-transition prediction and same-start action ranking?
7. Does improved coverage produce a statistically supported MPC success gain? If not, is the remaining bottleneck proposal coverage, prediction/ranking, short horizon, or primitive execution?
8. Did each ensemble converge, overfit, or remain underfit, and what evidence from the saved train/validation curves supports that diagnosis?

## 14. Stop rules and scientific discipline

- Do not train a DiT or add L2/macro dynamics in this phase.
- Do not expand the benchmark before the fixed-system hypotheses are resolved.
- Do not use confirmation roots to tune the collector, model, cost, or controller.
- Do not count reset proximity, UMAP proximity, or constructed states as executed connectivity.
- Do not call ordinary translation coverage evidence of improved flipping coverage.
- Do not report only successful videos; preserve representative failures and object losses.
- Do not change several bottlenecks simultaneously after a failed gate. Diagnose proposal coverage, execution, data, prediction, and planning separately.
- No method is named the winner unless it improves the registered rare-transition metrics and downstream MPC under matched conditions.

The strongest valid outcome is not necessarily that Ours52 wins. A clean result that greater rare-transition coverage does not improve ensemble-MPC would falsify the current data hypothesis and identify the next bottleneck.
