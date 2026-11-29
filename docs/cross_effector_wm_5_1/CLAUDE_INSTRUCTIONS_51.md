# Phase 5.1 — Coverage- and connectivity-driven play for one fixed contact system

Status: execution specification; no Phase 5.1 experiments have been run by this document.  
Created: 2026-11-24.  
Execution agent: Claude Code. Begin execution immediately after reading this file; do not wait for another planning round.  
Primary question: for one fixed box–screwdriver–fixture system, how should play states, resets and contact actions be selected to maximize both physically meaningful state coverage and empirically verified transition connectivity, without spending most of the budget on near-duplicate episodes?

## 1. Scope and non-goals

Phase 5.1 changes one component only: **play-data generation**. It does not train a world model, run MPC, expand to another object/tool/grasp, or revise the paper. The deliverable is a controlled comparison of play collectors and an evidence-backed choice of collector for the next world-model phase.

Use the registered Phase 5 track-B system exactly:

- target: `036_wood_block`, the approximately 93 × 94 × 210 mm long box;
- held tool: `ycb:043_phillips_screwdriver`;
- rigid grasp: `043_phillips_screwdriver:g0`;
- fixed physics and decomposed collision from `docs/cross_effector_wm_5/ASSETS_5.json`;
- fixed 8 mm step geometry and pose from that manifest;
- finite tabletop and its physical edge;
- fixed attachment: no tool motion inside the gripper.

Copy the relevant asset values and their source hash into the Phase 5.1 run manifest. Do not edit or overwrite Phase 5 data, checkpoints, reports or results. New work uses only:

```text
docs/cross_effector_wm_5_1/
scripts/v51/
src/opportunistic_play/phase51/
results/phase_5_1/
interesting_results/51/
```

The authoritative execution record is `docs/cross_effector_wm_5_1/REPORT_51.md`; create it before the first run and update it in place. Also create `RUN_LOG_51.md`, `RESULTS_51.md`, `HANDOFF_51.md`, and an immutable machine-readable experiment registry.

### Immediate resource constraint

At plan creation, the filesystem had only approximately 3.2 GB free. Recheck RAM, swap, disk, active services and projected output size before launching. Do not remove or recompress prior artifacts, terminate unrelated applications, or overwrite old results. Use compact, streaming storage and a hard free-disk stop. If the full registered comparison cannot fit while retaining a safe reserve, complete the bounded smoke comparison and record the resource block rather than risking old data. Store rejected duplicate proposals as small metadata records, not trajectories or simulator snapshots.

## 2. Research claims to test

### H1 — Coverage

A collector that explicitly selects low-density physical states and under-sampled contact descriptors will cover more valid object-pose and contact-state cells per charged simulator tick than uniform play, Phase 3/4 graph-guided continuation, and the current Phase 5 matched-sibling collector.

### H2 — Connectivity

A collector that explicitly targets graph frontiers, missing reverse transitions, component bridges and path shortcuts will produce a larger set of states that are reachable from the canonical start by executed action chains, and shorter reliable paths between reachable landmarks, than coverage-only collection.

### H3 — Efficiency

A persistent state–action novelty cache will substantially reduce executed near-duplicate interactions without reducing coverage or connected coverage. Repetition is permitted only in a separately budgeted verification queue for estimating the reliability or multimodality of a high-value transition.

These are three distinct tests. Do not collapse them into a single hand-weighted score. Report the coverage–connectivity Pareto frontier and efficiency separately.

## 3. Core distinction: visitation is not reachability

Maintain two independent facts:

1. **A state was initialized or restored.** This contributes to local-state coverage only after physical validity checks.
2. **A state was reached by executing an action from another state.** This creates a directed transition edge.

An artificial reset, simulator restore, nearest-neighbor relation or 2D-embedding proximity is never a physical edge. A transition edge exists only when the logged simulator rollout starts at the recorded source state, executes the recorded command or primitive, and terminates at the recorded destination state. `A → B` does not imply `B → A`.

The graph is a materialized view of the transition table, not the primary data format. All analysis must be reproducible from append-only state and transition records even if no graph library is used during collection.

## 4. State representation

### 4.1 Full state for exact restore and dynamics records

Each archived source state stores the complete simulator snapshot required for faithful restore, including object and robot state, controller state, rigid tool pose, fixture/table state and relevant velocities. Snapshot restore must pass the existing position, rotation, velocity and contact-consistency checks before use.

### 4.2 Behavioral descriptor for coverage and search

Define a lower-dimensional descriptor `phi(s)` with both continuous and categorical fields:

```text
object position p_world
object orientation q_world
object linear and angular speed bins
stable / transient flag
support face or support-edge identity
table-support active
fixture-contact active and contacted fixture patch
tool-contact active and object contact patch
tool contact mode: separate flags for stick / slide / pivot / separating
distance and signed direction to the step
distance and signed support margin to the table edge
overhang fraction when near the table edge
```

Do not force table support, fixture contact, tool contact and pivot into one mutually exclusive class: they may co-occur. Keep a raw descriptor and a symmetry-reduced box-pose view. The box is nearly square in cross-section, so report whether a result changes under the registered geometric symmetry set; do not silently merge orientations.

### 4.3 Density estimation

Do not construct a single dense grid over raw SE(3); most cells are physically invalid and the table constrains motion to several lower-dimensional support manifolds. Use a hierarchical density index:

1. partition by stable/transient state, support identity and contact flags;
2. within each partition, use multi-resolution translation bins and SO(3) geodesic bins;
3. maintain visit counts, unique-root counts and k-nearest-neighbor density in the standardized continuous descriptor;
4. cap the contribution of stationary ticks from one rollout so that holding still for 200 ticks does not count as 200 independent visits.

Register bin scales before the comparison. Suggested starting scales for smoke tests are translation `{5, 10, 20}` mm and orientation `{5, 15, 30}` degrees. Node merging for the executed transition graph should additionally require compatible support/contact labels and compatible velocity bins. Run a tolerance sensitivity plot; the conclusion must not depend on one arbitrary resolution.

## 5. Transition and action records

### 5.1 Append-only schema

At minimum, write the following records atomically:

```text
StateRecord
  state_id, run_id, source_scene, full_snapshot_ref
  phi_raw, phi_discrete, timestamp
  origin = canonical_root | reached | restored | constructed_reset
  parent_transition_id, physical_validity, restore_validity

TransitionRecord
  transition_id, source_state_id, destination_state_id
  primitive_family, executor_version, full_action_parameters
  commanded_tick_actions, measured trajectory/contact summary
  duration_ticks, termination_reason, object_lost, safety_abort
  source_action_signature, accepted_for_discovery
  verification_group_id or null

ResetRecord
  reset_id, selected_state_id or constructed_pose
  selection_bucket, selection_score components
  validation result and cost

ProposalRecord
  source descriptor, proposed action signature
  accepted | skipped_as_duplicate | infeasible | unsafe
  nearest prior signature and novelty distance
```

The full trajectory may remain in the existing Phase 5 shard format. Deduplicate snapshots by content hash. Keep raw action and contact logs for accepted transitions; keep only compact metadata for skipped proposals.

### 5.2 Persistent state–action novelty cache

The cache key must include the source-state cell and an action signature:

```text
primitive family
object contact surface / edge / corner and local patch coordinates
screwdriver affordance patch
approach-direction cone
tangential / normal / vertical direction bins
preload or commanded displacement / impedance bin
speed or magnitude bin
duration bin
family-specific arc, overhang or target-rotation parameters
executor version
```

Before simulation, reject an exact occupied key and resample. Also compute a continuous novelty distance so that five visually indistinguishable perturbations in adjacent quantization bins cannot consume a batch. Try a bounded number of replacements; if no novel feasible action exists at the source, choose a different source state.

Discovery executes each state–action neighborhood at most once. A separate verification queue may repeat a high-value transition at most two additional times, only when it is a new contact-mode transition, a component bridge, a face change, a possible reverse edge, or an outcome suspected to be multimodal. Verification ticks are charged and reported separately. They do not inflate unique coverage or unique-edge counts.

For branches from one snapshot, enforce diversity across contact patch, direction and duration. Do not fill `K` with small perturbations that map to the same signature. This directly addresses the repeated four-to-five visually similar episodes in prior play videos.

## 6. Contact-action proposal space

Retain the strongest executable Phase 5/3.11 families where applicable:

```text
slide, poke, yawarc, seat, hpivot, tpivot, recontact,
to_edge, eflip5, release/settle, bounded random interaction
```

Do not assume the current `scripts/v5/play5.py` family restriction is complete: it currently omits `to_edge` and `eflip5` even though the Phase 3.11 executor supports them. Add them only after direct smoke validation on the fixed box system. Record entry failures and actual executor versions.

### 6.1 Surface contact sampling

Sample object contact locations with explicit strata rather than proportional only to mesh area:

- face interiors;
- edge bands;
- corner neighborhoods;
- lower side patches near table or step support;
- upper side patches with large moment arms;
- currently exposed underside patches near a safe table overhang.

Represent a contact location by mesh element plus local coordinates, not only a world point. Sample the screwdriver patch as well: tip, shaft segment and handle/end regions that are collision-valid under the frozen grasp. Filter proposals using full mounted-tool and gripper geometry.

### 6.2 Direction, magnitude and duration

For each contact patch, sample:

- inward normal, normal-plus-tangent and approximately tangential directions;
- upward/downward components where geometry permits;
- clockwise/counterclockwise moment directions;
- several bounded speed, preload or impedance levels;
- logarithmically spaced short, medium and long duration classes.

The robot is position/impedance controlled, so contact force is an observed outcome unless the controller genuinely exposes a force target. Do not record a sampled “force” as commanded force when it is actually displacement, speed or impedance. Always log measured simulated contact force/impulse separately.

Long actions must be contact-closed programs, not open-loop repetition:

```text
approach and acquire contact
  → establish load
  → advance while object rotation/translation progresses
  → pause or redirect if force rises without motion
  → recover or terminate after contact loss/support slip
  → release and verify settling
```

Vary both the maximum duration and feedback-triggered stopping time. This permits sustained pivots while preventing a long failed push from consuming the entire budget or ejecting the object.

### 6.3 Matched boundary probes

Matched sibling data remains valuable only near a meaningful transition boundary. From the same pre-contact state, vary one or two factors such as contact location, approach direction, preload, arc direction, step gap or overhang. Use it to distinguish pivot versus slide, tip versus no motion, maintained versus lost contact, and safe versus falling overhang. Do not make matched siblings the default for ordinary states.

## 7. Reset and source-state selection

### 7.1 Valid source pools

Maintain four pools:

1. **Canonical roots:** the fixed Phase 5 broad-side start family with bounded planar/yaw jitter.
2. **Reached archive:** states created by executed transitions; these carry a genuine action path from their ancestor root.
3. **Validated constructed states:** collision-free, dynamically plausible low-density poses, including other stable support faces, near-step states, edge-supported tilts and safe table overhangs.
4. **Transition-boundary states:** reached or constructed states near contact acquisition/loss, slide/pivot boundaries, unstable edge support and release/settle boundaries.

Constructed states are useful for learning local physics but are never counted as canonical-root reachable until an executed chain connects them. Unstable constructed states should begin action promptly after validity checks; long settling would erase the intended state.

### 7.2 Coverage bucket

Choose a descriptor partition with low unique-root occupancy or low kNN density, then choose a valid source state in or near that partition. If no archived state exists, propose a constructed reset and label it. Select an action whose expected contact patch and direction are under-sampled from that source cell.

### 7.3 Connectivity bucket

Operate only on the graph of executed transitions. Target, in order:

- frontier nodes reachable from the canonical root with under-sampled outgoing actions;
- nearby weakly connected components that lack an executed bridge;
- missing reverse transitions for a useful one-way edge;
- high-cost existing paths for which a direct or shorter local transition may exist;
- disconnected constructed-state neighborhoods that are close in descriptor space to a reached state;
- incomplete physical chains such as `free/table support → approach step → fixture contact → pivot → new support → release`.

Descriptor proximity proposes a connection attempt; it does not certify the edge. Use local primitive search or short action chains to attempt the bridge and store only the realized destination. Do not require all safe states to be strongly connected: gravity, object loss and some support changes are intrinsically directional. Exclude terminal lost/invalid states from the main connectivity metric and report them separately.

### 7.4 Boundary bucket

Select successful and failed siblings near an observed transition boundary and perturb the smallest number of factors. This bucket exists to cover causal contact alternatives, not to replay the same successful tip many times.

### 7.5 Adaptive full collector

Start smoke testing with a registered mixture of coverage, connectivity, boundary and fresh/random exploration. A reasonable initial proposal is `35/35/20/10%`, but freeze the exact mixture before the first matched development comparison. Thereafter, adapt only at coarse checkpoints using deficits in the four metric families; log the pre-update and post-update weights. Do not adapt using downstream WM or task-success feedback in this phase.

## 8. Compared collectors

All collectors use the same asset, physics, root generator eligibility, primitive library, safety checks, charged-tick accounting and random-seed schedule. Re-run them in this exact fixed context; historical aggregate results are context, not matched Phase 5.1 baselines.

| Label | Operational definition |
|---|---|
| `U51` — Uniform play | Uniform eligible source selection and uniform feasible action-family/parameter sampling; no coverage/connectivity score. |
| `G0c51` — Local graph continuation | Phase 3.6/3.8 local best-child continuation, reproduced on the fixed system. |
| `GR51` — Global graph reset | Historical inverse-visit/global archive reset with macro-deficit guidance, reproduced on the fixed system. |
| `M51` — Matched-sibling play | Current Phase 5/4.1 milestone resets and matched sibling batches, including its original repetition behavior. |
| `Cov51` — Coverage only | Hierarchical low-density source/action selection plus the novelty cache; no connectivity targeting. |
| `Conn51` — Connectivity only | Frontier/bridge/reverse/shortcut targeting plus the novelty cache; no low-density reset objective. |
| `Ours51` — Coverage + connectivity | Coverage, connectivity, boundary and fresh exploration with the persistent novelty cache. |
| `Ours51-noDedup` | The full selector with duplicate suppression disabled; use only for the smallest budget needed to isolate efficiency. |

If implementing every inherited baseline requires substantial refactoring, wrap their existing selectors rather than copying their collectors. Do not change their semantics to make the interface uniform. Record any unavoidable implementation difference.

## 9. Evaluation metrics

Compute every curve against charged simulator ticks and wall-clock time. Charged ticks include root validation, restore validation, navigation, contact execution, recovery, release and settling.

### 9.1 Coverage metrics

Primary:

- occupied behavioral-descriptor cells at each registered resolution;
- area under the occupied-cell-versus-charged-tick curve;
- effective number of visited cells from the state-visit entropy;
- distinct support/contact-mode combinations;
- distinct realized macro transitions `(support/contact descriptor → support/contact descriptor)`;
- state coverage and transition coverage per 1,000 charged ticks.

Also report reached-only coverage, constructed-reset-only coverage and their overlap. A collector must not appear better merely because it teleports to more poses.

### 9.2 Connectivity metrics

Build a directed graph after descriptor-based node merging and report tolerance sensitivity. Primary:

- number of occupied cells reachable from canonical roots through executed edges;
- reached-cell fraction relative to the union reference set across matched collectors;
- pairwise directed reachability among a frozen common landmark set;
- largest weakly connected component size and largest strongly connected component size, both absolute and fractional;
- distinct bridge transitions between support/contact partitions;
- weighted shortest-path cost for reachable landmark pairs, where cost includes executed ticks and object-loss risk;
- route replay success on a small frozen set of discovered chains, executed continuously from the canonical root without intermediate resets.

Report unreachable pairs separately rather than assigning an arbitrary large path length. A smaller graph can have a deceptively high connected fraction, so always show absolute connected coverage next to fractions.

### 9.3 Diversity and efficiency metrics

- proposed and executed state–action signatures;
- near-duplicate proposals skipped before simulation;
- executed near-duplicate rate under continuous-distance auditing;
- unique state cells, edges and mode transitions per 1,000 ticks and per wall-clock hour;
- fraction of budget spent on discovery, verification, reset validation and failed entry checks;
- action entropy across contact patch, direction, magnitude, duration and primitive family;
- object-loss, workspace-abort, invalid-restore and no-contact rates.

### 9.4 Registered decision bars

Treat these as falsification thresholds, not success claims:

- `Ours51` should reduce executed near-duplicate state–action neighborhoods by at least 50% relative to `M51` at matched budget;
- it should improve multi-resolution occupied-cell AUC and canonical-root connected-cell AUC by at least 20% over `U51` and the strongest reproduced graph baseline;
- its route-replay success should not be lower than that baseline by more than 10 percentage points;
- object-loss rate must not increase by more than 5 percentage points.

If coverage rises but connected coverage does not, reject the connectivity mechanism within the tested scope. If graph statistics rise only under a permissive node tolerance, report the result as inconclusive. Do not move the thresholds after seeing the comparison.

## 10. Two-dimensional visualization

The requested 2D latent view is a visualization, not the primary metric.

1. Standardize the registered descriptor using one frozen transform.
2. Fit one deterministic UMAP embedding on the union of matched-run states, with a fixed seed and method labels hidden during fitting. Also provide a PCA projection as a stable reference.
3. Apply the same embedding to every collector. Do not fit a separate 2D map per method.
4. Color nodes by support face, contact flags, stable/transient status or source origin; use panel columns for collector.
5. Draw only executed transitions as directed edges. Show resets as separate markers or a reset timeline, never as connectivity edges.
6. Highlight canonical-root-reachable nodes, components, bridge edges and shortest paths.
7. Audit embedding distortion by reporting the correlation between original descriptor distances and 2D distances over a frozen pair sample.

Produce:

- matched 2D coverage panels;
- density heatmaps;
- directed connectivity panels;
- coverage and connected-coverage growth curves;
- action/contact/duration histograms;
- a graph-growth video synchronized with the simulator rollout at 1.0× simulation speed;
- a short duplicate-audit reel showing representative prior matched siblings and proposals skipped by the new cache.

The graph-growth video should show the live simulation on the left and the common 2D map on the right. Add a node only when a state is accepted and an edge only after its rollout completes. Keep the raw high-resolution videos in `interesting_results/51/` with provenance.

## 11. Fast execution sequence

### 5.1.0 — Audit and freeze

- Record git state, active jobs, resources and hashes.
- Quantify repetition in a deterministic sample of existing Phase 5 play: signature collision rate, continuous nearest-neighbor distances and repeated visual families.
- Freeze descriptor, distance, node-merge, action-signature and charged-budget definitions before comparing collectors.
- Create the report, registry and handoff files.

### 5.1.1 — Unit and integrity tests

Test:

- quaternion/SO(3) distances and box symmetries;
- deterministic descriptor and action signatures;
- multi-resolution density counts;
- snapshot hash deduplication;
- faithful restore for stable and transient states;
- no graph edge created by reset;
- directed edge ancestry and continuous route reconstruction;
- exact and near-duplicate rejection;
- atomic resume after intentional termination;
- free-disk stop behavior.

### 5.1.2 — Primitive smoke validation

Run a few direct executions for each family from physically appropriate states. Validate contact acquisition, duration control, logging and safe termination. Do not spend the comparison budget on a family that always fails entry. For `to_edge/eflip5`, verify transport, safe overhang and lift separately before enabling the full chain.

### 5.1.3 — Tiny collector smoke

Run every collector for a very small identical charged budget and one paired seed. This is a wiring/visualization test, not a result. Confirm that `Ours51` actually selects all registered buckets, the novelty cache persists across scene batches, and plots are regenerated from records rather than hidden collector state.

### 5.1.4 — Matched development comparison

Use one paired seed and approximately 2,000 charged ticks per collector, or the smallest registered budget that reveals stable growth curves. Include all eight conditions. Diagnose failures and make at most one pre-registered implementation repair per mechanism; rerun the complete development matrix after a repair.

### 5.1.5 — Frozen confirmation comparison

Freeze code and configuration. Run at least three paired seeds at a matched budget, proposed default 4,000 charged ticks per seed and collector. The principal set is `U51`, `G0c51`, `GR51`, `M51`, `Cov51`, `Conn51`, and `Ours51`; run `Ours51-noDedup` only to the registered efficiency budget. If resource limits require a smaller confirmation budget, freeze it before the first confirmation seed and report the reduced statistical power.

Use paired bootstrap intervals across seeds and paired checkpoint differences along each growth curve. With only three seeds, emphasize effect sizes and consistency rather than claiming strong significance.

### 5.1.6 — Route replay

Before reading replay outcomes, select a small deterministic set of chains covering planar motion, step contact, table pivot, fixture pivot, support-face change and table-edge behavior where available. Replay each chain continuously from its canonical root. No reset or true-state teleport is allowed between primitives. Report the exact number attempted, completed and failed by failure mode.

### 5.1.7 — Analysis, videos and closeout

- Generate all primary plots from the immutable registry.
- Render coverage/connectivity panels and graph-growth videos.
- Write a concise result that answers H1–H3 separately.
- Name the winning collector only if it improves both coverage and connected coverage under the registered metrics.
- Record what remains unconnected and why.
- Do not start WM/DiT/ensemble training in Phase 5.1.

## 12. Expected failure signatures and responses

| Observation | Interpretation | Next action inside Phase 5.1 |
|---|---|---|
| More pose cells, unchanged reached cells | Constructed resets improve local coverage but not physical connectivity | Shift development mixture from constructed coverage roots to bridge attempts; do not alter confirmation. |
| High graph node count, low unique contact modes | Pose bins are fragmenting ordinary pushing | Tighten descriptor audit and report mode coverage; do not advertise node count alone. |
| Strong SCC fraction but few nodes | Collector cycles in a small easy region | Use absolute connected coverage and coverage–connectivity Pareto plots. |
| Long actions dominate loss | Duration sampling lacks progress/safety gates | Repair contact-closed stop/recovery logic, then rerun development. |
| Dedup suppresses useful multimodality | Signature is too coarse | Keep discovery single-shot but send high-value signatures to the bounded verification queue. |
| UMAP looks separated but original metrics tie | Projection artifact | State the tie; 2D visuals never override original-space metrics. |
| `eflip5` adds many ticks but no transitions | Entry/transport/lift remains unreliable | Disable it for confirmation with the development evidence recorded; retain the failed diagnostic. |
| Connectivity rises but route replay fails | Edges cannot be composed because hidden/controller state is omitted or restore artifacts dominate | Expand node compatibility and execute whole-chain validation; do not claim connected manipulation. |

## 13. Related work and positioning

Use these works to justify design choices, not to claim that Phase 5.1 reproduces them:

- [KPIECE: Kinodynamic Motion Planning by Interior–Exterior Cell Exploration](https://www.kavrakilab.org/publications/sucan-kavraki2009kinodynamic-motion-planning.pdf) biases tree growth toward under-covered boundary cells in a low-dimensional projection. Phase 5.1 borrows coverage-aware expansion but learns an empirical transition dataset under contact.
- [Go-Explore: First Return, Then Explore](https://arxiv.org/abs/2004.12919) archives states, returns to them and deliberately explores outward. Phase 5.1 uses exact simulator restoration while explicitly separating reset visitation from physical reachability.
- [Skew-Fit](https://proceedings.mlr.press/v119/pong20a.html) formalizes state-covering exploration through a maximum-entropy goal distribution. Phase 5.1 uses density-biased source selection but does not train a goal-conditioned policy.
- [Contact Mode Guided Manipulation Planning](https://arxiv.org/abs/2105.14431) uses environment–object contact modes to guide continuous and discrete manipulation search. It motivates contact descriptors and mode-transition coverage rather than pose-only coverage.
- [HiDex: Hierarchical Contact Exploration](https://arxiv.org/abs/2307.00383) separates object/environment contact reasoning, robot contacts and control optimization. It motivates hierarchical source and action selection.
- [Search on the Replay Buffer](https://arxiv.org/abs/1906.05253) plans over previously observed states using graph search. It motivates treating replay records as a planning structure, while Phase 5.1 requires simulator-executed edges instead of learned or proximity-only edges.
- [Approximately Optimal Global Planning on a Graph of Reachable Sets](https://arxiv.org/abs/2601.10827) covers object space with mutually reachable sets and links them for global contact-rich planning. This 2026 preprint is conceptually close to coverage plus connectivity, but its quasi-dynamic SE(2) setting and model-based reachable sets differ from our empirical 3D support-face transitions.
- Classical [probabilistic roadmaps](https://www.cs.cmu.edu/~motionplanning/papers/sbp_papers/PRM/prmbasic_01.pdf) motivate sparse local connections and shortest-path queries instead of attempting every state pair.

The likely methodological contribution, if supported, is not “using a graph.” It is a **contact-aware data acquisition objective that jointly measures state coverage, executed transition connectivity and simulation efficiency, with reset provenance and duplicate suppression**. Keep this wording provisional until results establish a benefit.

## 14. Reporting requirements

Every result table must state collector definition, seed count, charged ticks, wall time, descriptor resolution, node-merge tolerance and whether constructed resets are included. Report counts with denominators. Use the same human-readable method labels in tables, plots and videos.

The closeout report must answer:

1. Which collector covers the most physical state/contact space per charged tick?
2. Which collector produces the largest canonical-root-reachable state set?
3. Does explicit connectivity guidance beat coverage-only guidance?
4. How many simulator ticks were saved by duplicate suppression?
5. Which contact transitions remain undiscovered or disconnected?
6. Are apparent connections continuously replayable without reset?
7. Is the selected dataset suitable for the next WM comparison, or is primitive/executor coverage still the limiting factor?

Keep negative results, failed primitives and object-loss examples. Do not infer future WM or MPC gains from play metrics alone; Phase 5.1 establishes data quality only.

## 15. Autonomous-execution and preservation rules

- Follow `CLAUDE.md`, `AGENTS.md` and `skills/embodied-ai-paper-writer/SKILL.md` for reporting.
- Preserve the dirty worktree and all prior results. Make changes only in Phase 5.1 paths unless a narrowly scoped shared bug fix is essential; document such a fix before applying it.
- Use bounded, resumable jobs with atomic outputs and a ledger. A sudden laptop shutdown may lose only the in-progress unit, never completed records.
- Monitor RAM, swap, thermal state and disk. Do not kill Chrome or unrelated user processes.
- Do not launch uncontrolled parallel simulators. Prefer one resource-guarded process and reuse loaded assets safely.
- Continue autonomously through implementation, smoke tests, matched comparison, visualization and reporting. Ask the user only if a genuinely new authorization or destructive action is required.
- Stop Phase 5.1 after the data-collection conclusions are supported or falsified. Do not silently expand into world-model training or cross-category experiments.

## Completion gate

Phase 5.1 is complete only when:

- the fixed physical system and every collector are hash-registered;
- reset visits and executed edges are provably separated;
- duplicate suppression is persistent and quantitatively audited;
- coverage and connectivity are evaluated in the original descriptor space at multiple tolerances;
- all principal collectors have matched confirmation budgets and paired seeds, or a clearly documented resource-limited shortfall;
- at least one set of graph paths has been replayed continuously;
- common 2D coverage/connectivity visualizations and a synchronized graph-growth video exist;
- reports, metrics, videos and raw registry agree;
- no downstream WM or MPC claim is made from this phase alone.

