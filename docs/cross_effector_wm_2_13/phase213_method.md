# Phase 2.13 — Transferable Contact-Transition Graphs for Borrowed Dexterity

**Status:** Proposed research method (not an experimental result)  
**Setting:** ManiSkill 3, xArm7 + parallel-jaw gripper holding rigid everyday tools, tabletop targets and passive wall/step fixtures  
**Question:** Can **state-aware, transferable contact-transition graphs** make goal-free play more sample-efficient and produce better multi-contact action proposals for a cross-tool × cross-object × cross-fixture world model and MPC?

## Executive explanation — one minute

The robot begins with a deliberately simple scene: tool **A**, target **1**, fixture **i**. It plays without a task goal and discovers **which object configurations it can reach**, **which contacts occur**, and **which short action sequences make useful transitions** (slide → wall brace → pivot → support-face change). These experiences form a graph: *nodes are physically distinct, reproducibly reached object/contact states; edges are executed actions, contact sequences and their observed outcomes*. It spends relatively more time learning the first graph. It then meets a slightly different tool B and **translates its existing graph** into B's geometry, testing and repairing proposed edges rather than relearning blindly. Next it transfers to new objects and fixtures. A common world model learns dynamics across the resulting experience library. At control time, graph retrieval supplies **plausible multi-step contact sequences**, while the world model evaluates candidate trajectories and MPC replans after each real observation.

**The crucial change from Phase 2.10b/2.12 is to transfer *how to reach a useful state*, not merely *which contact to attempt from the present state*.** An instruction such as "push high on the left face" is often worthless from a flat, unbraced pose. An executable sequence such as "slide toward wall → establish brace → approach off-center → tip around lower edge" can change the state's available contact modes. This must be *tested*, not assumed.

## 1. Starting evidence and testable hypotheses

The Phase 2.12 diagnostic (`RESULTS_212.md`, 2026-11-05) found that transferred wall-contact rankings are useful, but guided play did **not** generate more tipping events than uniform play. Only 12/24 frozen states offered any tip among 150 sampled candidates, mostly near-unstable standing configurations; 122/133 tip-directed actions in guided play were executed in states where the sampled alternatives could not tip. Approximately 43% of new-tool proposed contacts had no valid instantiated approach. Online local updates also obscured the distinction between true and shuffled transfer. Phase 2.10b found no demonstrated equal-budget WM/MPC advantage for its transferred atlas; pose-changing/repose success remained especially difficult. Thus do not describe older H1 as established.

**H1 — Reachability-aware exploration.** A graph frontier policy that deliberately discovers paths to *tippable or fixture-useful states* improves **distinct reachable state-mode transitions per charged simulator tick** versus uniform play and versus state-blind contact ranking.

**H2 — Structured transfer.** Mapping a graph between adjacent tools/objects/fixtures reduces *new-context data* needed to recover the same verified graph coverage and rare-mode transition performance. The benefit survives frozen-source, shuffled-edge and order-ablated controls.

**H3 — Graph-informed MPC.** Proposals assembled from feasible graph paths produce more verified plans with support-face changes and better closed-loop task success than identical-budget primitive sampling or a static atlas, given the **same world model and MPC evaluator**.

**H4 — Downstream dynamics.** At identical total simulator ticks and training compute, graph-guided play improves *mode-balanced* 10/30/60-step world-model prediction in new contexts; if only graph-MPC improves, report that separately rather than claiming the WM improved.

**H5 — Generalization limits.** Shape/physical descriptors predict when transferring a graph is better than random or when negative transfer occurs; graceful fallback to uniform play and standard MPC should prevent major regressions on OOD tuples.

The contribution, if supported, is **experience-conditioned transfer and sequencing of executable contact transitions**. It is *not* the first proposal to represent contact modes as a graph or to plan over their sequences.

## 2. Curriculum: what does "adjacent" mean?

Let context `c=(T_a,O_j,F_k,theta)` combine a held tool, target object, fixture category, and continuous scene parameters. Keep the no-fixture condition as a distinct baseline, not a fictitious ninth fixture.

### 2.1 Geometry and physics descriptors

| Factor | Descriptor (available from known simulation assets, not sensed point clouds) | Why it matters |
|---|---|---|
| Target O | Normalized 3D shape point samples, bounding-box aspect ratios, principal axes, convexity, support-polygon/face adjacency, COM-to-support-edge lever arm, mass, inertia, friction | Contact reachability, stability, roll/pitch tipping threshold, support-face reachability |
| Held tool T | Shape point samples, usable tool contact patches and normals, lever arm from TCP, grasp attachment, IK/collision reach envelope, mass/inertia, friction | Which wrench and approach directions it can realize |
| Fixture F | Wall vs step topology, active contact face normals/edges, height, length, thickness, pose relative to target, friction, free-space clearance | Which bracing/edge-pivot transitions are possible |

Keep target/tool/fixture *roles distinct* even if the same item can play different roles. Preserve the existing Phase 2.10b rigid COM/TCP + mesh-point representation and fixed-jaw 7D action interface unless evidence justifies a change. The point samples are **mesh-based geometric inputs**, not claimed to be RGB-D observations.

### 2.2 Order constrained by similarity **and** difficulty

Define `d(c,c') = w_o d_o + w_t d_t + w_f d_f`, where each term includes geometry and an explicitly marked physics-property distance. A difficulty proxy may include the inverse fraction of feasible approach samples, expected distance to a wall/step, required tilt over the current support edge, collision bottlenecks and the number of distinct contact surfaces. **Difficulty is not identical to shape complexity:** a smooth cylinder may be geometrically simple yet hard to stabilize; a thin flat box may be far harder to tip than a cube. Calibrate the proxy from a small frozen pilot; report uncertainty.

Construct a **partial order / nearest-easier-neighbor curriculum**: select the closest feasible unvisited context among candidates with similar or moderately greater calibrated difficulty; allow a documented exception when no suitable neighbor exists. Do not assert that all three axes can be monotonically ordered globally. Optimize transfer along the curriculum with a greedy/MST-inspired low-distance ordering, with seed-based randomized tie-breaking. Report curriculum path, distances, difficulty estimates and violations. A hard-to-easy or shuffled curriculum is a necessary ablation.

Use an **anchor + expanding frontier**, rather than a naive 512-context Cartesian sweep:

1. Anchor `A–1–i` (largest allowed initial share), build and characterize from scratch.
2. Tool axis: `B–1–i`, `C–1–i`, ... with transferred priors, increasingly small default budget but *adaptive extra budget* when graph distance/uncertainty is high.
3. Object axis: `A–2–i`, `A–3–i`, ... then select cross-axis combinations (e.g., `B–2–i`, `C–3–i`) where predictions are uncertain or transfer should be useful.
4. Fixture axis: start `A–1–ii`, transfer relevant prior contexts; propagate to selected tool-object pairs, then `iii` etc.
5. At each stage, use the nearest **verified** source graph(s), not always the original anchor. Allow 1–3 source graphs with confidence weighting, and show exactly which source edges were inherited.

**Resource rule:** do not invest in all 8×8×8 = 512 training combinations in 12 hours. Use all 8 categories on each factor but sample a balanced, reproducible sparse subset of tuples. Document observed vs never-seen combinations. Preserve full 3×3×3=27 traversal for the *demonstration* (not automatically 27 full training budgets).

## 3. The correct graph: directed stochastic contact-transition **multigraph**

For context `c`, construct `G_c=(V_c,E_c)`. Separate **three layers**:

- **State layer V:** what object and environment configuration was actually reached (including contact affordances and stability).
- **Mode layer M:** the sequence of physical contact constraints during an edge (what touches what, stick/slide/separate). Not merely an end label.
- **Experience layer E:** one or more *verified* short action segments that connect state cells, with uncertainty and provenance.

A single pair of states can have multiple qualitatively different actions, modes and outcomes. The graph must therefore be directed and allow parallel edges and stochastic successors. **Do not collapse a successful tip, a no-contact miss, and a fixture-assisted tip onto one averaged transition.**

### 3.1 Nodes — object configurations, not just poses

A node contains:

```text
node_id; context_id; position_xy_bin; height/support_bin;
orientation_cell (gravity-aligned roll/pitch + yaw modulo object symmetries);
settled_support_face_id / contact patch; fixture-contact mode;
velocity regime (settled vs transient, optionally binned twist);
relative object↔fixture geometry; stability margin; representative q/vel;
visits; reachability confidence; timestamp; examples[]
```

Use a coarse-to-fine `SE(3)` approximation suited to tabletop manipulation: translation bins (e.g., 2 cm), orientation cells (e.g., 15–20°, adjusted for object symmetries), plus support-face and contact mode. Maintain fine continuous poses within each cell. Represent object symmetries explicitly; do **not** label equivalent yaw states different discoveries. Preserve transient/on-edge nodes because a tipping path may pass through unstable states. Avoid exponential contact-state explosion: keep *relevant* modes only and aggregate repeated visits with counts.

**Coverage `C_V`** is the number/volume of *reachable sampled cells* visited, stratified by orientation, position and support face, per 1,000 **charged simulator ticks**. The size of all mathematically possible `SE(3)` bins is **not** a defensible coverage denominator: use a fixed reachable-reference sample or report unique occupied bins with explicit bin definitions. Also report connected components and shortest-path reachability from standardized start states.

### 3.2 Edges — actions and modes, with executable evidence

Each attempted edge logs:

```text
edge_id; src_node_id; target_candidate_cell; context_id;
source_graph_id, source_edge_id, mapped_edge_id (if transferred);
requested_contact (object frame), actual_first_contact (object frame);
tool_patch, approach, tcp_waypoints, action_sequence [a_t in [-1,1]^7];
IK/collision/fixture feasibility, phase durations, charged ticks;
contact trace [(pair, on/off, stick/slide/separate, normal, force, time)];
realized_mode(s), reached_node_id, support-change onset and settled result;
peak/settled tilt around horizontal axes, face-change indicator;
force peak/integral, slip, simulator quality flags;
trial_count, success_count, posterior outcome distribution, confidence;
seed, replay state and trace/video path, invalid/reason code
```

A candidate is **not** a successful edge until executed and verified. Keep attempted/invalid edges in a separate *proposal ledger* to diagnose the funnel: `proposed → instantiated → IK-feasible → physically contacted → desired contact mode → target state reached → settled retained`. The current Phase 2.12 funnel and contact-point discrepancy (target vs first touch) should remain visible.

Mode labeling: distinguish contact pairs tool↔target, target↔table, target↔wall/step; contact establishment, separation, sticking and sliding; tool-induced vs gravity-only transitions; contact onset vs **settled** support-face change. Support-face change, pivot, wall brace and slide can coexist; use a **multi-label time trace**, not a mutually exclusive priority label. Record horizontal-axis changes (roll/pitch) separately from yaw. Do not count passive face changes without tool contact as tool-induced successes.

### 3.3 Graph expansion = reach new *states* and *mode transitions*

At each decision select an executable short action, or a *bridge sequence* of 2–4 such actions leading to a frontier node:

`score = w1 E[new reachable orientation/support cell] + w2 E[new contact-mode transition] + w3 P(reach frontier state enabling a rare mode) + w4 calibrated WM/graph uncertainty + w5 fixture-assisted roll/pitch progress − w6 charged tick cost − w7 risk/force − w8 repeated known failure`.

Calculate expected gains only from permitted past observations/models. **Never use a counterfactual simulator oracle to choose deployment actions**; the oracle is for post-hoc diagnosis. Keep a **fixed nonzero uniform-executable exploration floor** (initial proposal: 30–40%) and an explicit wall/step/roll–pitch quota when reachable; mark quotas as *targets*, not guaranteed outcomes. Make weights configurable, preregister before evaluation, ablate state-frontier and fixture terms separately.

**State-aware tipping:** compute an *approximate tipping-feasibility score* from support polygon, COM, torque/lever arm, relative wall position and sampled approach feasibility; learn residual calibration. If tipping is not feasible from this state, choose a *bridge-to-tip* successor first (slide nearer fixture, brace, change contact patch, establish an edge-on support), rather than spending all proposals on impossible direct tips. Avoid treating a mechanically implausible bridge as proven until it executes.

**Graph growth and verification:** extend from reached frontier nodes, use short repeat trials to estimate stochastic edge reliability, and occasionally verify reverse/multi-step path consistency. Save failure outcomes and unreachable counterexamples. Maintain a **bounded top-K edge reservoir** for each `(source state cell, contact-mode signature, outgoing target cell)` plus representative videos; store counts sufficient to reconstruct statistics. Freeze snapshots regularly.

## 4. Transfer between graphs: alignment, gating, repair

For source `c_s=(A,1,i)` and destination `c_t=(B,1,i)`, or a changed object/fixture:

1. **Retrieve:** coarse nearest neighbors in geometry/physics descriptor space; return `K<=3` candidates, plus null/no-transfer option. Calibrate similarity with measured transfer success; do not use task outcomes from held-out OOD tuples to select their prior.
2. **Align nodes:** map orientation/support-face cells via gravity, canonical object axes and symmetry; map fixture-relative positions using fixture local frame; preserve actual metric gap to wall/step and support-edge stability rather than blindly scaling positions.
3. **Translate contacts:** convert object-surface local contact coordinates/normals to new mesh regions; project source tool's desired wrench/contact role onto **destination held tool's usable patches**, pose and TCP; solve orientation/approach/collision/IK constraints. When object geometry changes, recompute torque and expected contact normals, not only geometry distances.
4. **Gate:** reject or downweight contact mapping with no reachable approach, near-zero useful lever arm, incompatible contact topology, excessive force, poor friction/COM match or a missing supporting fixture. Log exact rejection reason.
5. **Repair:** try limited local surface/pose perturbations and constrained contact projection, then execute a small number of short trials; update *destination* edge posteriors without mutating the frozen source snapshot. If failures persist, fall back to uniform or fresh frontier sampling.
6. **Combine:** transferable canonical structure supplies candidate *transition sequences*, while destination verification determines empirical reliability. Record `parent_edge → mapped_candidate → validated_edge` lineage, including missing and newly discovered edges.

For transfer to object 2, map *support-face adjacency/topology* as well as local geometry. For a step vs wall, some transition types are **not topologically homologous**; match only compatible contact roles. Graphs cannot safely be assumed isomorphic. Do not allow source labels to dominate repeated contradictory destination data.

A conservative transfer confidence can be `p_transfer = p_source(edge outcome) × sim_geometry × p_IK × p_mode_compat × p_destination_calibration`. Use meaningful terms and calibrated numbers, not arbitrary products when terms are unmeasured. Display confidence and invalid reason. **Frozen-prior vs online-adapted transfer must remain distinct experimental arms**, avoiding Phase 2.12's shuffled-control contamination.

### 4.1 Compare graphs in at least four ways

1. **Canonical geometry similarity:** target/tool/fixture descriptor distances, visible with feature-specific scores. Do not pass off shape similarity as graph similarity.
2. **Node/state-coverage overlap:** align nodes and measure weighted intersection-over-union (or recall/precision) of visited `state × support × fixture-contact` bins. Show which graph reaches new orientations.
3. **Transition-mode overlap:** matched verified edges based on `(aligned start-state, contact trace, aligned successor)` with reliability weights; matched/missing/contradictory edges. Plot directed mode-transition matrices and Jaccard/F1. A size-adjusted graph edit score is optional; avoid exact graph edit distance for large graphs.
4. **Functional transfer similarity:** from matched held-out starts, how often can an edge/path from source be instantiated and executed in target, and does the *same mode and settled result* occur? This is the most decisive metric; report with bootstrap CIs.

Optional (only after basic metrics work): approximate graph optimal transport / Gromov–Wasserstein to match latent relational structure, Laplacian spectra for coarse topology, graph embedding UMAP for discovery. These are **descriptive**, not substitutes for physically verified transfer.

## 5. Conditioned world model and graph-MPC

### 5.1 World model (WM)

Preserve a **single cross-context dynamics predictor** initialized from a frozen documented baseline where compatible: input `s_t` (rigid target pose/twist, TCP pose/twist, mesh-sampled target/tool geometry, fixture boxes + poses/physical descriptors), actual low-level action `a_t∈[-1,1]^7`, optionally contact-mode belief/graph-local prior; output predictive distribution for `s_{t+1:t+h}` or autoregressive `s_{t+1}` and (preferably) auxiliary contact-mode/support-face probabilities. Use ensembles/uncertainty where already supported, not an unbounded graph encoder rewrite. The graph is primarily an **exploration/plan-proposal memory**, not a replacement for learned dynamics.

Train on **executed** transitions from graph-guided play at equal charged data budgets and equal model architecture/updates vs the baseline. Split by factor IDs and tuple IDs, *never by random adjacent timesteps only*. Report free-running position, orientation, roll/pitch, contact onset, settled support-face change, predicted vs observed mode matrices and calibration at 10/30/60 ticks. Stratify by ID/target-OOD/tool-OOD/fixture-OOD/combined OOD, and by mode; keep a separate, sufficiently populated rare-tip panel.

### 5.2 Graph-informed action proposals + WM-MPC

Given current observation `s`, goal `g` (object configuration), tool/fixture geometry:

1. Retrieve closest **verified graph**(s), align their start-node neighborhoods to `s`. Use graph learned from training contexts only for OOD zero-shot queries.
2. Generate up to a bounded number of **candidate paths**, 1–4 edges: A*/beam search over edges with cost `−log p_success + length/ticks + geom mismatch + force + WM uncertainty + goal distance`; include *bridge states* (e.g., wall approach before tip). Multi-goal success is evaluated on target object pose, not just graph node names.
3. Reinstantiate each next edge into an executable tool TCP/action sequence; collision/IK check; discard infeasible/uncertain paths. Keep **uniform primitive + Phase 2.10b library proposals** as fallbacks/diversity.
4. Score the surviving short *action sequences* with the **same frozen conditioned WM, same planning budget and safety penalties** as baseline MPC; optional 2.10b hindsight reachability V may rerank but must be a controlled ablation.
5. Execute only the first bounded chunk, observe, update graph-local belief, replan. Do not open-loop execute full multi-step graph paths without observation and contact verification.
6. Record the full candidate funnel, rank, predicted plan graph path, WM rollout, real simulator rollout and failure reason. Score endpoint and intermediate opportunities (not just terminal distance).

A graph can retrieve a possible *route through contact modes* while the WM remains responsible for predicting the continuous effects of each action. Compare the same WM with and without graph proposals to isolate MPC effects. On OOD inputs, score retrieval confidence and include a clear no-graph path; **negative transfer is a measured failure**, not filtered from the final success denominator.

## 6. Diagnostic figures and demo-quality videos

All rendered simulation footage must derive from **logged, actually executed ManiSkill simulator states**. For candidate imagined plans, label them **WM PREDICTION / NOT EXECUTED**. Never use kinematic pose playback of hypothetical actions as if they were executed physics. Sync visual timestamps with edge IDs, graph updates and source traces. Offer H.264 MP4 (ordinary browser codec), optional WebM/GIF previews, a thumbnail and a CSV/JSON manifest. First produce plain usable charts; elaborate animations only after reliable evidence collection.

### V1 — The growing graph: **A–1–i → C–3–iii**

**Hero video**, approximate 2–4 minutes, 16:9 split screen. Left: ManiSkill sim (visible held tool, target, wall/step, contact force arrows, roll/pitch gauge); right: graph in a stable canonical layout, current node pulsing, new reached node appearing, executed edge lighting in a color denoting observed mode, failed proposal marked as a red ghost and then removed from the *verified* graph. Small lower strip: elapsed charged sim ticks, context (A-1-i...), current source graph, graph size, support-face coverage and cumulative stable tips. Each context transition uses a clearly marked **SCENE RESET / NEW TOOL/OBJECT/FIXTURE** slate; graph library persists, physical simulation state does not. Cover the 27 grid cells in a chosen curriculum order with short genuine clips (not 27 full-length episodes). Expand a mini-map to make A-1-i's longer play visibly different from rapid transferred adaptation.

### V2 — **Twenty edges, one graph — the edge microscope**

Deterministic seeded sample of **20 verified edges** from a single selected graph; stratify to include rare fixture/tip events where present. If fewer than 20 eligible edges exist, show all and clearly state the count. The graph initially shows all currently verified nodes; for each edge: (i) source node and the edge **pop forward**; (ii) run its **actual logged simulator rollout** in a large picture-in-picture, with contact normals/forces and orientation marker; (iii) highlight the reached target node and final mode/outcome; (iv) fade edge back into context, move to next. Overprint `edge k/20`, path `v12→v44`, `precontact → brace → tip`, predicted versus observed outcome, force, settle verification, edge confidence. Hold long enough to read (3–7 s per edge), provide pause/step controls in the artifact. **This is a sampled tour, not evidence of overall success**; link to unbiased aggregate stats.

### V3 — **Graph DNA: similarities and missing structure**

Two synchronized graph panes with identical alignment/layout and node semantics: source `A–1–i` vs destination `B–1–i` (and second row `A–1–i` vs `A–2–i`). Draw shared verified transitions **green**, source-only **amber**, target-only **blue**, contradicted **magenta**, infeasible mappings **dashed gray**. Hover an edge to play both actual rollouts from matched states. Separate toggle: geometric descriptors vs state overlap vs mode overlap vs *verified transfer success*; show the respective number, uncertainty and sample size. Include **difference graph**, aligned contact-mode transition heatmaps and a 2D orientation/support-cell coverage map. Use a stable graph layout (canonical bins / anchored fixed coordinates) to prevent force-layout motion being mistaken for structural change.

### V4 — **Bridge-to-tip path visual explainer**

Three synchronized panels on matched initial conditions: uniform primitive, state-blind atlas and graph frontier. Show time-aligned real rollouts; annotate "flat pose — direct tip infeasible", "move beside fixture", "brace", "pivot", "settled new face" **only when these events actually occur**. Beside each, a causal timeline `state → contact role → next state`, horizontal roll/pitch curves, support-face markers and predicted/actual contact points. Include negative examples where graph picks an infeasible state or fixture obstructs rather than helps.

### V5 — **Curriculum transfer filmstrip / family tree**

27 labeled mini-panels (3 tools × 3 objects × 3 fixture types/poses); reveal in visit order, each accompanied by source graph arrows (`A1i → B1i`, `A1i → A2i`, etc.), `ticks-to-X% coverage`, graph additions vs reused verified edges, geometry distance and negative-transfer warnings. Show individual **context resets**, do not claim a single continuous robot episode spans different objects/tools.

### V6 — **MPC thought process**

For a fixed test trial: left the observed simulator rollout; center the chosen graph path (nodes/edges and bridge states); right 4–6 WM-predicted candidate rollout thumbnails (label `PREDICTED`) and risk/goal/feasibility scores. Each control step highlights which candidate was scored and which 1st action actually executed. Then side-by-side baseline with **exactly the same initial state**, wall and goal. Show both successes and failures, preselect some clips with fixed rules before inspecting outcomes.

### V7 — **Where transfer breaks (forensic dashboard)**

Sankey/funnel: `retrieved → aligned → instantiated → IK feasible → first contact → desired mode → settled transition`; synchronized clip on clicking each failure stratum; source/dest first-contact location vectors, normals and wrench arrows. Special charts: `P(any tip reachable from state)` vs graph distance to nearest empirically tippable state; orientation coverage (sphere/unfolded box-face map); force vs novelty Pareto; graph growth `nodes/edges/modes/tips per 1k charged ticks`; confidence calibration and failure videos.

**Artifact navigation:** (1) *What is being tested?* 4 lines; (2) *Top-line verdict* with denominators; (3) *Hero graph movie*; (4) *Graph DNA and 20-edge microscope*; (5) *Matched videos*; (6) *Learning and MPC metrics*; (7) *Failure cases*; (8) *Reproducibility*. Use plain method names (`Uniform play`, `Frozen contact atlas`, `Graph-frontier play`, `Graph-MPC`), concise legends, explicit `ID/OOD`, and never conflate predicted with executed traces. Self-contained offline HTML/JS preferred; no giant embedded base64 videos in artifact source.

## 7. Experiment design and measurements

### 7.1 Tiny causal mechanism study — before scaling

Use **3 tools × 3 objects × 3 fixture configurations**, same simulator, no robot hardware. Fixtures should include a straight wall, a low step and a wall/step with different pose/geometry if supported by existing assets. Choose assets by audited collision geometry; do not fabricate unavailable meshes. **Anchor A-1-i** gets most play. Report learning curves every fixed number of charged ticks, then carry the graph through all 27 contexts with adaptive but bounded budgets. Paired seeds, identical initial-state distributions, identical physics limits and horizon. Freeze source graphs for the frozen-transfer arm.

**Required comparison arms** (minimum paired subset if compute-limited):

| Arm | Exploration | Transfer | MPC proposals | Identification |
|---|---|---|---|---|
| U | Uniform feasible play | none | baseline library/primitive | control |
| S | Phase 2.12 state-blind frozen contact atlas | point-contact ranking | baseline | old-H1 mechanism |
| G0 | Graph frontier including bridge states | **no source graph** | baseline | state-awareness alone |
| G1 | Graph frontier + mapped source graph | frozen + calibrated destination repair | baseline | graph transfer |
| G1-shuffle | Same graph explorer, shuffled source edges / source-IDs | wrong source structure | baseline | transfer-specific negative control |
| G1-order | Same G1, shuffled curriculum order | matched total ticks | baseline | curriculum effect |
| P0/P1 | Same frozen data and same WM | none vs verified graph retrieval | baseline vs graph-MPC | planner isolation |

Do not cross every arm with all 512 tuples. **Measure improvement in newly reached states, not only numbers of attempted contacts.** Use 2–3 matched seeds for high-value contrasts; if time-limited keep one seed as *pilot* and do not report strong inferential claims.

### 7.2 8/8/8 train and 4/4/4 held-out test

Build a **category-disjoint** set: 8 training held-tool categories, 8 training target-object categories, 8 training fixture *categories/configuration families*, plus 4 unseen categories of each for OOD. Fixture OOD must include meaningful parameter shifts (dimensions, pose/height), not only a renamed ID; preserve wall-vs-step/contact topology labels. Avoid round objects if inconsistent with the current box/edge-on tipping study; log actual asset IDs after repository inspection.

- Training: staged **sparse, balanced** factorial design touches all 8 levels of each factor, but only a preregistered subset of the 512 possible tuples. Reserve unvisited within-domain combinations to measure compositional generalization.
- Test groups: (a) seen categories/seen tuples ID, (b) seen categories/unseen combination, (c) target OOD only, (d) tool OOD only, (e) fixture OOD only, (f) pairwise OOD, (g) all-three OOD; mix representative combinations from 4×4×4 rather than pretending 64 OOD contexts are all fully explored during the run.
- Zero-shot OOD: new objects/tools/fixtures available as **geometry descriptions only**; no adaptation data. Separately report *online adaptation* at 0/500/2000/5000 **charged simulator ticks** per held-out context; no updates to globally held-out evaluation episodes or test-goal labels.
- Play arms use the **same simulator tick budget**, charged for exploration, rejected rollouts and counterfactual branches; add separate wall-clock and IK compute accounting.
- WM training uses the same architecture, optimization seed budget, data quantity/equivalent ticks and update counts. MPC uses same WM, scoring candidates, timing/horizon and closed-loop budget.
- Maintain paired held-out tasks (`reorientation`, `reposition`, `repose`) with emphasis on support-face changes. Report **micro and macro rates**, denominators, seed/tuple strata and paired CIs. The old 80% ID and OOD targets remain **aspirational**, not acceptance evidence.

### 7.3 Primary vs diagnostic metrics

**Primary:** (i) AUC of distinct verified *reachable state × support-face × contact-mode transition* coverage vs charged ticks; (ii) sample-to-threshold for graph coverage and first *tool-induced settled* roll/pitch face change; (iii) WM **mode-balanced 30-tick** free-running error on frozen held-out data; (iv) paired graph-MPC minus baseline-MPC success, especially OOD/reorientation/repose. Report bootstrap CI over **scene/seed clusters**, not thousands of correlated edges treated as independent samples.

**Diagnostic:** transfer matched-edge precision/recall, edge realization probability, graph components/connectivity, shortest verified path to target support face, valid contact approach %, first-contact displacement cm, failure funnel, wall/step contact usefulness, roll vs pitch vs yaw, force exceedance rate and integral, computation/tick, graph memory bytes/context, graph retrieval latency, WM mode confusion and calibration. Track two-stage success `reach bridge state` then `tip`, since a single rare tip may be misleading.

**Stop/reject rules:** No graph benefit if matched-budget state/mode coverage is unchanged or worse; no H2 evidence if G1 does not outperform G0 and G1-shuffle on fresh contexts; no H3 evidence if graph-MPC uses more compute yet does not improve paired success; distinguish unsupported, negative transfer, and insufficient sample. Prefer clear negative results with diagnostics over invented 80% claims.

## 8. Implementation boundaries and scientific integrity

- Smallest change to existing 2.10b/2.12 code: graph adapter around **existing contact proposal executor** and replay ledger; do not rewrite ManiSkill or retrain everything before evidence.
- Keep physically distinct scene state, objective goal, source/target graph snapshot and WM prediction in separate typed records. Support deterministic replay with `(context, seed, reset state, action trace)`.
- **Data provenance:** store sim tick charges, mode labels, exact stage/seed/asset split, source graph checkpoint, model checkpoint, plan budgets and frozen-selection timestamp. Encode edge IDs into videos; every shown clip must link to raw logs.
- Any changed action interface, fixture count, physics params or held-tool grasp must be explicitly documented, and baseline re-evaluated under identical changes.
- Honest limitations: approximate contact-mode labels from simulation, partially observed future real contacts, mesh descriptors assumed available, high-fidelity simulator transfer still unproven, reachability of rare states unclear, and graph size grows without aggregation. Future sim-to-real: avoid policies that require privileged contact-force sensing at deployment; use force labels only as simulation supervision/diagnostics unless future hardware supports it.

## 9. Relevant literature — what to borrow, and what remains new

1. **Lynch & Mason, “Stable Pushing: Mechanics, Controllability, and Planning,” IJRR 1996.** Multiple contacts constrain feasible pushing and support robust path planning. Borrow contact feasibility/controllability thinking, not 3D-state coverage assumptions. https://doi.org/10.1177/027836499601500602
2. **Huang, Cheng & Mason, “Efficient Contact Mode Enumeration in 3D,” WAFR 2020.** Enumerates physically possible sticking/sliding/separating modes; use as inspiration for *small, local contact-mode compatibility checks*, not global exhaustive enumeration. https://publications.ri.cmu.edu/efficient-contact-mode-enumeration-in-3d
3. **Cheng, Huang, Hou & Mason, “Contact Mode Guided Sampling-Based Planning for Quasistatic Dexterous Manipulation in 2D,” ICRA 2021.** Contact modes guide sampling and primitive synthesis. Our graph is learned from *executed goal-free play* and transferred across contexts. https://doi.org/10.1109/ICRA48506.2021.9560766
4. **Cheng, Huang, Hou & Mason, “Contact Mode Guided Motion Planning for Quasidynamic Dexterous Manipulation in 3D,” ICRA 2022.** CMGMP uses mode-guided tree expansions and generates multimode plans without a fixed primitive sequence. Borrow state/mode-aware expansion and quasidynamic caution; add learned, reusable cross-context graph experience. https://arxiv.org/abs/2105.14431
5. **Hou, Jia & Mason, “Manipulation with Shared Grasping,” RSS 2020.** Exploiting environment contacts and checking robust mode feasibility. Motivates purposeful wall/step bracing rather than counting every fixture touch as useful. https://publications.ri.cmu.edu/manipulation-with-shared-grasping
6. **Huang et al., “Autogenerated manipulation primitives,” IJRR 2023.** Contact-mode lattice and graph-based synthesis of primitives. Differentiate **mode lattice of possible constraints** from this proposal's **empirical graph of verified state transitions under specific tool/fixture geometries**. https://doi.org/10.1177/02783649231170897
7. **Cheng et al., “Enhancing Dexterity in Robotic Manipulation via Hierarchical Contact Exploration” (HiDex), RA-L 2023.** Hierarchical environment modes/object motion, robot contacts and control; motivates the two-level graph-mode + feasible-action search. https://doi.org/10.1109/LRA.2023.3333699
8. **Najafi, Shah & Lopes, “Robot contact language for manipulation planning,” T-Mech 2018.** Contact graph paths decompose manipulation into controller subtasks; motivates using edge paths in MPC. https://doi.org/10.1109/TMECH.2018.2801568
9. **Liu et al., “Approximately Optimal Global Planning for Contact-Rich SE(2) Manipulation on a Graph of Reachable Sets,” 2026.** Offline reachability graph + online path composition; useful modern comparison, but ours addresses goal-free graph discovery and transfer across tool/target/fixture geometry. https://publications.ri.cmu.edu/approximately-optimal-global-planning-for-contact-rich-se2-manipulation-on-a-graph-of-reachable-sets


10. **Hou, Jia & Mason, “Fast Planning for 3D Any-Pose-Reorienting using Pivoting,” ICRA 2018.** Demonstrates sequences of table pivoting and compliant rolling to reorient 3D objects with a simple two-finger gripper, including states outside stable placements. Particularly relevant to preserving *transient* intermediate nodes and roll/pitch paths. **Difference:** their gripper holds the object itself; here it holds a *tool* contacting a separate target. https://publications.ri.cmu.edu/fast-planning-3d-pose-reorienting-using-pivoting
11. **Holladay, Paolini & Mason, “A General Framework for Open-Loop Pivoting,” ICRA 2015.** A mechanics-based pivoting reference; useful for reasoning about gravity-assisted rotations, stability and failures. https://publications.ri.cmu.edu/a-general-framework-for-open-loop-pivoting

**Research boundary:** the central empirical claim is not that a graph exists, but that **a state-aware, physically verified graph library transfers faster, contains paths to rare supported orientations, and improves fixed-budget world-model learning and/or MPC**. Each clause must survive its own ablation.
