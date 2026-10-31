# Phase 2.8 — General-Object Opportunistic Manipulation: Autonomous Implementation and 12-Hour Experiment Plan

**Instruction to Claude Code:** Execute this plan in the existing `opportunistic_play` repository, not merely describe it. You are authorized to inspect/modify code, create a new branch, launch experiments, monitor outcomes, debug failures, revise configurations, and publish artifacts without waiting for user replies. **Work continuously for up to 12 hours of elapsed time from execution start, including overnight. Do not waste the unattended night in idle status-refresh loops.** Use the time for actual compute, debugging, adaptation and analysis. Stop launching new work at the deadline, checkpoint/recover jobs, and produce the best substantiated result. Do **not** misrepresent unfinished experiments as complete; do not promise a target success rate.

> **Scientific objective:** Make the *three-stage* pipeline — (A) goal-free cross-object/cross-effector play and effect library, (B) geometry/contact-conditioned world model, (C) generic contact-sequence MPC — work across **15 training YCB target objects and 5 genuinely unseen target objects**, **excluding all balls**, with **8 distinct held YCB tools (effectors)**. Aim for **>=70% train-object task success** and **>=60% unseen-object zero-shot success** across the fixed benchmark, with significantly smaller world-model multi-step errors than Phase 2.7. Targets are aspirational, not claims.

## 0. Ground truth from previous phases; diagnose before scaling

Read `FULL_METHOD.md`, Phase 2.5/2.6/2.7 plans, results, logs and source code. Actual Phase 2.7: original cube-trained L40+W40 scored **131/680 = 19.3%** on 12 target objects; newly trained cross-object L-obj+W-obj **100/680 = 14.7%** (train 77/460 = 16.7%; unseen 23/220 = 10.5%); library-only **79/680 = 11.6%**. One unstable tomato-can start caused **four no-contact successes per configuration**; corrected raw-equivalent counts are 127, 96, 75 / 680. W-obj held-out rotation error at 1/5/15 steps: **2.01° / 9.96° / 25.0°**; cube W40 gave 0.59° / 2.32° / 6.36° on a *different* validation distribution. Phase 2.5 with the fixed cube achieved **77% train-tool, 83% unseen-tool** and sim-MPC **87%** (only on that cube task). These are context, **not directly comparable benchmark scores**.

Do not assume that increasing ensemble width alone will repair Phase 2.7. It is necessary to isolate: (i) inadequate play coverage of contact transitions; (ii) object representation, dynamics and rollout errors; (iii) geometric feasibility/retrieval and planner-horizon errors; and (iv) impossible or ill-posed goals. Fix actual bugs before large-scale collection.

Preserve the previous experiments/checkpoints. Create `oct_31_general_objects_2_8` (or appropriate unique `phase_2_8` branch), `docs/cross_object_2_8/`, `results/oplay28/`, locked manifests, resumable job lists and a live result page. Do not overwrite phases 2.5–2.7.

## 1. Non-negotiable benchmark and anti-leakage protocol

### 1.1 Target objects: 15 train + 5 sealed OOD, absolutely no balls

- Enumerate **actual locally installed YCB mesh assets** and their collision geometry. Create a **frozen 20-object manifest** with `train:15`, `test:5`; exclude every sports ball, marble, sphere and near-spherical rolling object (including golf ball and softball). Do not replace them with near-spheres. Use a **geometry-defined, pre-declared eligibility filter** before seeing any Phase 2.8 success scores.
- Prefer a diverse but physically meaningful set of boxes, cans/containers, cups/mugs, dishes, asymmetrical/irregular and elongated objects. Candidate **pool only** (verify names/assets/geometry before selecting): `002_master_chef_can`, `003_cracker_box`, `005_tomato_soup_can`, `006_mustard_bottle`, `007_tuna_fish_can`, `008_pudding_box`, `009_gelatin_box`, `010_potted_meat_can`, `011_banana`, `014_lemon`, `016_pear`, `019_pitcher_base`, `021_bleach_cleanser`, `024_bowl`, `025_mug`, `026_sponge`, `036_wood_block`, `037_scissors`, `061_foam_brick`, `065-g_cups`, `072-c_toy_airplane`, `073-c_lego_duplo`, and other *verified* YCB meshes. Some candidates may be too large, unstable, symmetric, malformed, or overlap chosen tools; reject them **before freezing** using the same rules for train/test. Do not use item names as model inputs.
- Screen geometry and dynamics: loaded collision mesh is valid, robot can reach contact from the table, reasonable mass/size for robot and fixture, nonzero stable support, no spontaneous sliding/rolling on settling, and **nontrivial, physically meaningful target rotations**. Don't cherry-pick 20 easy objects. Stratify the 15/5 split by hull extent, aspect, local curvature, stable support modes and object class. Avoid near-duplicate shapes crossing train/test. Save all eligible/rejected meshes and reasons.
- Exclude target-object identities that are among the eight held-tool identities if possible; at minimum document overlap and ensure no target-side play or target-labeled WM training leaks from them. Never put the 5 OOD objects' target-interaction play in any effect library, WM training, normalization/statistics fitting, reward tuning, hyperparameter selection, or optimizer feedback.
- Freeze manifest and random seeds **before** collecting/evaluating. OOD objects can be used for a single frozen final evaluation and read-only error analysis, not iterative tuning. If methods need development-OOD feedback, use a provisional **12/3 internal split within the 15 training objects** with final refitting on all 15.

### 1.2 Eight in-hand held tools

Use **exactly eight distinct and complementary YCB effectors**, mounted in the existing fixed-grasp manner for the primary benchmark (the robot does not choose/switch its tool inside an episode). Recommended candidates from the prior pipeline: `apple`, `sugar_box`, `large_marker`, `fork` (four Phase 2.7 tools) plus `tuna_fish_can`, `spoon`, `medium_clamp`, `phillips_screwdriver`. Confirm that all exist and can be mounted; substitute using pre-declared geometry coverage if not. Balance blunt/rounded/flat/curved/long/irregular contact geometries, with protrusion and finger-body clearance checks. Use **all eight across data collection and final evaluation**, not just four. Keep a separate table of tool geometry and held-tool feasibility. Split is on **target objects**, not tools.

### 1.3 Goals, starts and success: make task general without making it easier

- Keep **10 Hz**, max **300 control steps**, existing 80-N trial-stop safety and the orientation error definition **<=30° for 3 consecutive ticks while supported** for backwards comparability; also report strict <=15°. Collect/log actual TCP/object motion and peak forces.
- Use a **shared, pre-frozen, shape-feasible goal generator**: yaw90, yaw180, plus reorientation to an alternate stable support pose (typically ~90° tipping when such a stable pose exists). Report separately how many trials use legacy exact flip90 versus a geometry-valid alternate-stable-pose target. **Never silently replace an impossible flip90 with a trivially easy goal.** Exclude candidates with no valid nontrivial reorientation from the common three-goal benchmark *before freezing*; use a separate exploratory benchmark for them. Symmetry-equivalent orientation targets must be rejected or handled by an explicitly documented symmetry-aware metric that does not manufacture successes.
- Build stable target poses from actual **mesh geometry, support faces/patches, center of mass, gravity and tabletop**. Don't assume cubes have six faces; don't hard-code `face_id`, `tilt_class` or a 90° horizontal-axis rule. Use a 15-mm step baseline for historical compatibility and optionally scale/jitter fixture geometry in a clearly separate robustness suite. All goal types must be reproducibly generated and independently checked for reachability/physical plausibility (not pre-solved via oracle search that leaks test results).
- **Settle object before creating target**: require e.g. >=20 consecutive physics substeps of |v| and |omega| below fixed tolerances; if it fails, reset from a predeclared stable pose or mark invalid, never count a passive roll as successful control. Require a meaningful starting error (>45° modulo legitimate geometric symmetries). Save `initial_error`, initial contact modes, settling trace, goal and object mesh in manifests. Keep a separate `no_contact_success` diagnostic and target exactly zero.
- Hold out episode seeds, start poses and fixture jitters from play and WM training; no reusing evaluation starts as play initializations. Identical starts/tool/goal among method comparisons.

## 2. Stage A redesign — General Object-Centric Goal-Free Play + Transferable Effect Library

**Problem in 2.7:** 48 combinations x 8k ticks and shape-keyed global body-frame effects did not transfer. More random actions of the same type are not enough. Collect *contact-rich, transition-rich, physically meaningful* experience across **15 targets x 8 held tools**.

### A1. Object-centric geometry and contact sampling (must implement)

Extend `play/starts.py`, `play/generic_primitives.py`, `play/collector.py`, `play/effect_library.py`:

1. For each target mesh, compute a **surface patch atlas** from uniformly/area-sampled mesh points (e.g. 128–256), normals, curvature, support potential and adjacency. Derive local contact frames from the local geometry; support curved and concave-ish objects; do not encode `cube face` or handwritten semantic labels. Cache atlas; make kinematic feasibility screens CPU-efficient.
2. Generate the existing generic contact-screw actions in these **local contact frames**: approach, contact depth, push/tangential/normal motion, optional tool rotation and recontact. Sampling may depend on generic surface features and sampled fixture surfaces, never object name or requested task goal.
3. Sample **tool-object, object-table, object-fixture** interaction opportunities. Enumerate *all* reachable fixture surfaces (including tabletop), not just the first step or nearest horizontal direction. Use rigid-body contact viability and gripper-body/tool clearance; account for real exposed tool geometry and avoid hand-gripper collision as in Phase 2.6 deep grasps.
4. Initialize with stable resting configurations and modest perturbations; include free, near-fixture and actual multi-contact configurations only if dynamically feasible and reachable. Recompute object-dependent standoff, clearance and ranges; remove any implicit 57-mm-cube constants.
5. Maximize diversity of actual **contact-graph transitions** (`none→tool`, `tool→tool+table`, `free→fixture-braced`, `sliding→pivoting`, `contact release`, changes of support pose, etc.), plus orientation/translation displacement, contacted patch and action family. These are generic physical transitions, not named tasks or goal labels. Track **realized** contact states rather than only kNN-predicted novelty. Preserve a uniform exploration quota so novelty models cannot lock into ineffective local modes.

### A2. Data budget and quality curriculum

- Default **warm-up 3,000 ticks per target-tool pair** (15x8x3,000 = **360,000 ticks**). Then an **adaptive 3,000-tick second pass** across all 120 pairs (= another 360,000), ordered by low transition coverage, high valid-contact opportunity and high conditional model error. Total nominal **720,000 ticks**, 1.875x Phase 2.7 play ticks (384,000). If time allows, extend high-value under-covered pairs to 8,000–12,000, not uniformly.
- If measured speed makes this impossible inside the 12-hour wall-clock: guarantee **all 120 pairs get a nonzero first pass**, then allocate remaining budget according to coverage. Do **not** consume the entire night collecting data without reserving time to train and evaluate. Checkpoint every ~100 episodes; implement resumable datasets and per-pair manifests.
- Use a compact effect library of **quality-filtered records**. Exclude collisions, physically impossible contacts, no-progress/stalled actions, unobserved postconditions, force violations; **retain failures separately** for supervised feasibility/success estimates. Deduplicate near-identical records in contact-frame feature space. Prioritize measured transitions and effects, not count of saved records.
- For each record store: mesh/shape descriptor, locally invariant object+tool contact patches, actual reachability and minimum clearance, initial support/contact graph, fixture identity and geometry, full primitive parameters, short state-action sequence, realized SE(3) effect, contact-mode transitions, postcondition state, force, time, success/failure and confidence/occurrence counts. Provide canonical `precondition_descriptor` and `effect_descriptor` suitable for cross-object retrieval and chaining.
- From current library records, bootstrap exploration **only when geometry+contact preconditions match**; otherwise explore uniformly/new patches. No teacher trajectory, no cube-specific flip rule. Demonstrate number of valid transitions per 1,000 ticks, support-mode coverage, novel contact states and unique effective effects per object-tool pair.

### A3. Test Stage A without conflating later stages

Ablate: prior Phase 2.7 play vs new contact-coverage play **at equal executed-tick budget**, and contact-patch matching vs basic global shape kNN. Measure precondition portability and realized effect accuracy on held-out *training-object* starts. The OOD five targets stay sealed. If <15% attempted intents make meaningful contact transitions, repair sampler/feasibility before investing in world-model size.

## 3. Stage B redesign — Cross-Object / Cross-Effector Contact-Aware World Model

**Problem in 2.7:** a 29-dimensional global hull descriptor was insufficient by itself for transfer across dramatically different object geometries; the 15-step 25° rotation error makes model-based ranking unreliable. A wider MLP without contact structure cannot reliably fix this. Reuse existing 7-member ensemble and codebase where possible, but **redesign geometric conditioning** first.

### B1. Geometry-conditioned interaction state (nonnegotiable)

Upgrade `models/features.py`, `models/ensemble_world_model.py` and training loader:

- Encode both held tool and target object as surface point sets with local **position, normal, curvature, signed distance, relative approach velocity**. Proposed defaults: ~96 tool points (existing), **128 target surface points**, 16–32 nearest tool-target candidate point pairs and 8–16 candidate target-table / target-fixture pairs; adapt counts if CPU/GPU bottlenecks require. Include joint contact-frame distances/normals for all three pairs. Cache static mesh encodings. Avoid a single fixed object-scale descriptor as the only object signal.
- Local PointNet/edge-feature aggregation + pooled global shape geometry; explicitly provide pairwise relative pose, gravity, velocities, support height/patch, and optional rough physical parameters **only if measurable/available at deployment**. Object/tool identity labels are never inputs. For nonuniform scales, normalize shape-relative geometry while retaining **absolute SI length/height/mass** features needed by physics.
- Include actual held tool AND gripper finger/body clearance. Surface SDF/contact calculations must support diverse mesh facets and use the Phase 2.7 chunked/coplanar-plane fix; never materialize huge `[batch, points, all_facets]` arrays.
- Maintain a compact contact graph with robot-object, object-table, object-fixture **predicted** contact states and mode probabilities. Simulator privileged contact impulses/modes are *training labels or an explicitly segregated privileged-state ablation*, **not assumed available during deployed rollouts**. At inference, seed from observations/inferred contacts and propagate predicted contacts; no feeding ground-truth future contacts from simulator. Add a test that zeros/hides privileged channels and verifies deployed inference works.

### B2. Learn geometry-preserving, mode-sensitive rigid motion

- Predict **rigid-body SE(3) increments**, velocities, contact activation/mode, impulse proxy, force-risk and uncertainty; rigidly compose object pose/shape during rollout. Preserve the existing rest/motion gate but verify it handles table support and spontaneous drift across object classes.
- Train with balanced sampling across **object, held tool, contact regime, rotation magnitude, and contact transitions**; bootstrapped 5–7 independent ensemble members. Noncontact frames must not overwhelm important contact-switching frames. Use a physically reasonable no-contact/rest prior without assuming every move is a cube pivot.
- Loss: normalized one-step pose/velocity, rotation geodesic loss, contact CE/focal/class-balanced loss, motion-gate loss, plus **4/8/16-step free-running rollout** loss. Weight actual contact-transition windows more; compare 4/8/16 schedules, not one huge undifferentiated long unroll. Never use true intermediate future contacts or future poses to feed back during predicted free-run loss. Include collision/interpenetration and support constraints where numerically stable, not brittle hard clamping.
- Ensure TCP/executor geometry uses actual action trajectory: verify gripper contact and projected TCP update are physically consistent. The previous 4-mm penetration projection is an approximation, not a universal truth. Validate by simulator comparison on short contact sequences. Avoid data leakage from teacher-forced validation or reusing training episodes.

### B3. Capacity / training schedule (conditional, not blind scaling)

1. Reproduce Phase 2.7 W-obj errors on its exact split and run shape/contact leakage/unit tests. First train **W28-S: 7x768** with the improved geometry/contact representation, balanced loader and scheduled multi-step loss. Resume and cache shape embeddings. Choose an initial GPU training budget of ~45–90 minutes depending on hardware.
2. If training+validation both underfit, GPU utilization/memory permit, and the geometry version beats the old model, train **W28-L: 7x1024** (or a memory-compatible 5x1024) with same splits/budget, optional stronger local interaction network. If train fit is good but validation bad, **do not increase capacity**: improve object-balanced sampling, regularization, contact representation, data coverage and OOD proxy validation.
3. If CUDA OOM: first reduce per-member batch 512→256→128, use mixed precision where stable, precompute static shape features/chunk SDF, reduce point pairs or ensemble size, and checkpoint every 500 steps. Never solve OOM by dropping object families or changing the sealed split.
4. Keep cube W40 and Phase 2.7 W-obj as diagnostic baselines; freeze identical validation episodes and contact-mode strata. Export the selected **single** model for all final tasks, without per-object fine-tuning.

### B4. Prediction accuracy gate and honest metrics

Measure test-episode **open-loop** rollout errors at 1/5/15 steps for rotation (degrees), translation (cm), contact transition F1, collision risk and calibration. Stratify by object family, tool geometry, in-contact vs free motion, support changes and fixture interaction. Include 5/15-step trajectories with action inputs fixed and predicted contacts recursively propagated. Report medians **and** mean/P90; otherwise resting frames can hide hard failures.

**Targets (aspirational):** 1-step mean rotation <= **1.0–1.5°**, 5-step <= **5°**, 15-step <= **10–12°** across the common validation set, with contact-transition performance measured separately. Also demand a material reduction from Phase 2.7 on a *same-split* comparison; do not compare W28 on easy 20-object nonball split only to W-obj's harder previous split and call it a causal improvement. If accuracy stalls, perform error-root-cause ablations before increasing width again.

## 4. Stage C redesign — Goal-Agnostic Contact-Sequence MPC

**Remove these from the main general method:** the handwritten `horizontal rotation >=30°` trigger, `translate-to-first-fixture` two-stage branch, fixed `frac_brace=0.3`, global brace-distance prior and cube resting-face-specific bonuses. Keep them only in a clearly labelled baseline. Planner must not know which goal is called `flip90`, what object category is used, or that tipping always requires a fixture.

### C1. Shape/contact-aware retrieval and feasibility

Modify `planning/skill_mpc.py` and library nearest-neighbor retrieval:

- Rank records by **desired SE(3) effect**, **tool-target local contact patch compatibility**, **support mode/contacts**, **fixture pose and surface compatibility**, **protrusion + tool/gripper clearance**, **known action feasibility**, and calibrated observed record reliability. Match contact frames and dimensionless geometric ratios where appropriate, while preserving absolute clearance and lever-arm information.
- Enumerate **all** available fixtures/table surfaces and no-fixture options; use scene geometry, not first-fixture/horizontal-approach rules. Reject unreachable motions and collisions (tool, fingers, table, fixture, object) before invoking expensive WM rollouts. Penalize a demonstrably unsupported geometry transfer rather than inventing an effect.
- Use object symmetry-aware goal distance only when mechanically meaningful and pre-declared; main goal cost evaluates goal attainment plus stability, safety, lifting and force constraints. Do not use object/tool names as planner features.

### C2. General **effect-record chaining**, not task-specific two-stage proposals

For each library record `r=(precondition, action, measured effect, postcondition)`, define learned/empirical compatibility `C(pre(B), post(A))` in a contact/geometry state representation.

1. Retrieve top-K possible terminal records **B** with effects toward the goal and valid terminal support.
2. If current state satisfies `pre(B)`, B is an ordinary direct candidate.
3. Otherwise, retrieve A records with predicted postconditions that satisfy B's precondition, including contact/support/fixture configuration changes. Expand a **beam of depth 2**, width 4–8; allow depth **3** only when necessary and within compute budget. This discovers `approach fixture -> pivot` if data support it, but also discovers direct rolling, self-supported tipping, recontact, or `rotate -> reposition` without knowing the goal's semantic type.
4. For chained `A→B`, **score the eventual A-then-B outcome**, not just the immediate progress of A; otherwise greedy MPC will never choose preparatory actions. Propagate mean/uncertainty and precondition probability through the chain; use a bounded shortlist to control online time. Execute the **first 2 ticks** of the selected intention and replan closed-loop; do not blindly commit all links.
5. Mix feasible direct retrieved actions, chained proposals, fresh geometry-sampled actions, and previously effective local perturbations. Start with <=24–32 total candidates and a measured CPU budget; adjust based on profiling, not per-object manual tuning.

**Illustrative generic objective**, not a requirement to force all terms literally:

`J(chain) = predicted_goal_error + λ1 * Σ(-log p(precondition satisfied)) + λ2 * execution_cost + λ3 * force/collision_risk + λ4 * CVaR_WM + λ5 * model_disagreement`.

No fixed brace prior. Contact state transitions must supply intermediate value. A pair of otherwise identical simulator states with different object identity labels should produce the same plan if their physical geometry/dynamics inputs are identical.

### C3. Dynamic model ranking and rollout horizon

- Start with Phase 2.5's **7-member CVaR 0.4**, horizon ~45 ticks, 2-tick feedback, 80-N cutoff as an interpretable baseline. Benchmark **short 15–25 step** rollouts and **longer 30–45 step** projections; if W28 15-step error is still high, long-horizon ranking can be harmful. For multi-stage contacts, score intent-level state predictions and replan; do not blindly feed a noisy 45-step open-loop forecast.
- Compare same proposed actions under **library-only**, **learned WM** and a limited **privileged SAPIEN sim-MPC** comparator (for diagnosis, not deployment). A big sim-MPC vs learned-WM gap indicates dynamics/ranking issue; a small gap but low absolute SR indicates proposals/feasibility/goals/execution. Use matched seeds and candidate sets.
- Keep force safety, motion stalls and early abort based on risk/progress; distinguish planner failures, execution/IK failures, prediction errors, and task infeasibility.

## 5. 12-hour unattended execution strategy — aggressive but adaptive

**No human confirmation gates.** In the repository, implement a single resumable orchestration entry point (e.g. `scripts/p28_autorun.py` or shell wrapper) with a monotonic **12-hour deadline**, per-job timeout, atomic outputs, checkpoint/resume, deterministic seed manifests, and stage-local failover. Log every command, git hash, dataset version, model hash, start/end time, memory peak and exit code. Use the existing `scripts/guard/` memory caps; **max GPU training concurrency = 1** and cap concurrent CPU simulator jobs according to measured RAM/throughput (initially 3–4). Do not load hundreds of mesh facets across large batches without chunking. Never run expensive SAPIEN sim-MPC across all cells by default.

The following are *planning allocations*, not guaranteed run durations. **Reallocate using observed throughput** and protect a minimum final evaluation window:

| Elapsed time | Workstream / decision |
|---|---|
| 0:00–0:45 | Inspect code, freeze 20 objects/8 tools, stabilize starts/goals, mesh/IK smoke tests, create run manifest and watchdog. Run 10-minute throughput benchmark. |
| 0:45–3:45 | Implement/execute Stage A: balanced contact-aware play on 15x8 combos, first 3k ticks each then coverage-based additional ticks. Start independent geometry/WM coding while play jobs run if resources permit. |
| 3:45–5:30 | Train W28-S and evaluate 1/5/15-step errors by mode; if feasible start conditional W28-L, but do not burn evaluation time solely on capacity. |
| 5:30–7:15 | Implement/run geometry-aware retrieval and record-chaining MPC; debug precondition, collision, kinematics and rollout with a small frozen dev suite. |
| 7:15–9:00 | Diagnostic ablations and **automatic corrective iteration** driven by error source; use internal 12/3 proxy split / held-out training episodes and starts, not sealed OOD test objects. |
| 9:00–11:15 | Freeze a final checkpoint/config and evaluate all **15 training + 5 OOD objects x 8 tools**, with fixed three-goal matrix; prioritize stratified coverage of all object-tool cells, then increase starts. Run needed baselines on matched subsets. |
| 11:15–12:00 | Verify metrics/seed counts, generate videos and correctly labeled object meshes, publish report/page, save handoff and reproducible commands; stop new jobs at hard deadline. |

**Minimum final coverage (priority order):** all **20 objects × 8 tools × 2 starts × 3 goal classes** when all are eligible = **960 trials**. Preferred if throughput permits: **3–5 starts** per tool-goal-object = 1,440–2,400 trials. A genuinely 2-start estimate is noisy; report Wilson confidence intervals and per-family counts, and do not claim precise statistical equivalence. If time runs short, **never discard a hard object/tool/goal cell** in favor of extra easy repetitions; complete the balanced matrix first. Maintain a separate development suite with 3–5 known seeds for rapid iterations. A full ~2,400-trial evaluation may be impossible within 12h; prioritize method quality and honest coverage over a fake complete grid.

**Overnight utilization policy:** Start play as soon as preflight passes. Queue the next task before previous one finishes; use resource-aware workers. When CPU simulators are occupied, use GPU for model training or CPU-light code/evaluation reporting; when GPU is busy, use spare CPU for play or dry-run tests. Update page every 30 min **in addition to** doing work, never leave the machine running only a refresh loop. If a stage repeatedly fails, switch to fallback and continue rather than wasting overnight hours. Do not promise delayed ChatGPT replies — all deliverables must be written locally to the repo as execution progresses.

### 5.1 Closed-loop automated diagnosis and adaptation (crucial)

After each dev checkpoint, compute: (a) physically valid intended contacts / 1k ticks, (b) realized support/contact transitions, (c) effect transfer residual, (d) 1/5/15-step WM errors **by contact regime**, (e) oracle/Sim-MPC vs hybrid ranking gap, (f) trial SR by goal, target shape and held tool. Then choose the next action:

| Observed failure | Autonomous action | Expected test |
|---|---|---|
| Many invalid/no-contact play moves | Fix contact frame/IK, clearance, initial states; resample coverage; do not just double raw data | Valid contact rate and transition coverage improve |
| Only easy sliding, little support/fixture change | Increase novelty weight for under-represented **generic contact transitions** and relevant starts; add balanced replay | More distinct transition counts without unsafe forces |
| Library retrieved records unreachable or preconditions mismatched | Enforce geometric matching, shape-scaled distance, finger-envelope collision and support compatibility | Executed candidate feasibility rises |
| Low one-step error, poor 15-step error | Increase **free-running multi-step loss**, correct contact-token recursion, audit rest gate/projection | Same-split 15-step error falls |
| High errors concentrated at contact switching | Balance contact-mode windows, improve local patch contact features/classification, consider shorter MPC horizon | Switch-conditioned F1/error improves |
| Both train and validation WM error high | Train W28-L / improve capacity after geometry debug | Both errors decrease, not train-only |
| Train error good, validation/OOD proxy poor | Better object-balanced sampling/regularization/shape transfer; do not blindly increase model | Held-out-object proxy improves |
| WM rollout good; sim-MPC also fails | Improve action proposals and chaining/feasibility; inspect goal feasibility/executor | Proposal oracle and SR rise |
| Sim-MPC succeeds, learned WM fails | Fix WM calibration/ranking, shorten horizon or stronger CVaR | Model–sim ranking gap closes |
| Yaw succeeds but support-change goals fail | Enhance **generic support-mode transition** coverage/chains, not hardcoded flip-brace | Support goal SR increases |

Use at most **2–3 meaningful candidate revisions per component** under the deadline; keep ablations and revert changes that harm the internal dev suite. Select final algorithm solely from training/development data; test OOD only after final freeze. If success is still below 70/60, prioritize clean diagnostics and a defensible scientific conclusion over artificial scoring changes.

## 6. Required ablation matrix and decision gates

Run the following as resources permit, holding starts/objects/tools/goals constant:

| ID | Play/Library | WM | MPC | Purpose |
|---|---|---|---|---|
| B0 | Cube L40 | Cube W40 | Phase 2.7 hybrid | Zero-shot legacy baseline on new eligible object set |
| B1 | Existing Phase 2.7-style global shape library | Existing W-obj or retrained baseline on 15 objs | Original hybrid | Fair previous method, same eligible set where possible |
| A | **New contact play + contact-frame library** | W28-S | Original MPC (no new chaining) | Isolate Stage A and WM improvements |
| B | New library | **W28-S vs W28-L** | Same proposals | Isolate representation/capacity and rollout accuracy |
| C | New library | Best W28 | **New geometry-aware retrieval only** | Isolate retrieval vs dynamics |
| D | New library | Best W28 | **Record chaining** (no two-stage/brace) | Full general algorithm |
| D-lib | New library | None | Record chaining/library-only | Isolate learned-dynamics contribution |
| D-sim | New library | Privileged simulator | Same D proposals + cost | Dynamics oracle on a *small matched dev subset* |

If budgets are tight, run B0, A, C, D on a **fixed stratified training/dev subset**, then final D on all 20x8; use a small D-sim subset. Do not compare configurations with different candidate budgets without reporting that confound. Code must be able to disable any of the three improvements with config flags.

**Milestone gates (not excuses to stop):**
- G0: Zero ball objects; 15+5 frozen target IDs, eight usable held tools; no mesh, goal, symmetry or settling defects.
- G1: Every 15x8 training cell sampled and logged, meaningful contact transitions with acceptable force/IK failures.
- G2: WM open-loop 5/15-step prediction error substantially lower on same-split held-out episodes than legacy W-obj; ambition <=5° / <=10–12°.
- G3: No flip-specific or first-fixture-specific branching in **general** planner; direct + contact-chained proposals work and have tests.
- G4: Overall SR objective **>=70% in-domain** and **>=60% OOD** on balanced fixed evaluation, with per-object/tool/task breakdown and honest confidence bounds. If not reached, report precise shortfall and root cause; never change goal distribution or split after viewing failures.
- G5: At least one valid demonstration each of environment-free manipulation, environment-assisted contact and an automatically discovered multi-contact chain (when physically feasible), with actual simulator contact states verifying claims; label failures explicitly.

## 7. Engineering/verification checklist — must not skip

1. Audit for hidden `cube`, `face_id`, `57 mm`, `first_fixture`, `flip90`, `horizontal-rotation-trigger` assumptions throughout `play/`, `models/`, `planning/`, and eval; parameterize/rewrite them for generic geometry. Keep legacy as frozen ablation only.
2. Test SE(3) coordinate transformations, body-frame effect transport, local surface frames, normals, convex hull sign, 3D mesh collision and gravity direction. Unit tests: rigidly rotate entire scene and preserve equivalent action/outcome prediction; exchange object identity tags while preserving geometry and get identical model features.
3. Ensure end-to-end object conditioning is not silently ignored in feature caching or `set_object()`; tool and target geometry **both** reach network output; test with swapped shapes while holding poses/actions constant.
4. Prevent data/label leakage: future contact tokens never provided at rollout; OOD target objects never in train replay, library, normalizer or model selection; held-out eval seeds outside play/training; auto-generated start selection does not use final goal to choose an easy state.
5. Fix Phase 2.7 bugs permanently: settle before goal, no spontaneous success, correct evaluated mesh in video panels and manifests, reset from shape-specific stable poses; count any invalid start and replace by a **pre-registered deterministic rule**.
6. Add profiler for wall-clock CPU per decision, proposed candidate acceptance, planner retrieval/WM time, force safety, GPU RAM and wall time. Avoid OOM/kill: mesh-plane chunking, memory capped jobs, atomic checkpoints, resume and watchdog; never run long computations on critical cluster login nodes if restricted.
7. Do not use no-contact self-rotation, teleportation, simulator-state reset during MPC or hand-selected evaluation goals as a shortcut. The only privileged simulator information for baselines is **explicitly flagged**.
8. Write code tests first for record A postcondition matching B precondition, with one tabletop-only fixture, multiple fixtures, and no-fixture scenes; direct plans must remain possible even if a step is present. Verify some chains fail deliberately when geometric preconditions are incompatible.

## 8. Deliverables to leave in repo by the 12-hour deadline

- `docs/cross_object_2_8/PLAN.md` — reconciled implementation plan and exact deviations from this document.
- `docs/cross_object_2_8/SPLIT.json` — 15 train, 5 sealed OOD targets and 8 tools, eligibility manifest incl. all exclusions, geometry stats and seeds.
- `docs/cross_object_2_8/METHOD.md` — precise generic Stage A/B/C definitions, all model inputs/outputs, training losses, proposal/chaining algorithm, no cube-dependent code paths, with runnable pseudocode/diagrams.
- `docs/cross_object_2_8/RESULTS.md` and `RESULTS_TABLES.csv` — denominators, balanced SR by 15/5 train/test, task type, object family, held tool, 1/5/15 WM errors, contact mode accuracy and ablations; include error bars and no-contact invalid count.
- `docs/cross_object_2_8/FAILURES.md` — quantitative categories + representative real videos; distinguish prediction/selection/feasibility/execution/ill-posed-goal failures, not just anecdotal clips.
- `docs/cross_object_2_8/RUN_LOG.md` — timestamped commands, failures, recoveries, checkpoint IDs, uptime, decisions and experiment versions; state exactly what finished before deadline.
- An updated artifact website/page with nonmisleading progress, correctly rendered target meshes, videos and model success/failure examples; visual comparison baseline vs full method. Do not write placeholder completion claims.
- New `scripts/p28_make_split.py`, `scripts/p28_autorun.py` (or equivalent), `scripts/p28_eval.py`, configs and unit/smoke tests, with a one-command reproducibility entrypoint and safe `--resume`/`--deadline-hours 12` options. **These are suggested deliverable names, not existing commands**: inspect the repository CLI before implementing actual calls.
- `docs/cross_object_2_8/HANDOFF.md` explaining exact next command, artifacts and best scientific conclusion for Phase 2.9.

**Finish with a compact user-facing terminal summary**: best in-domain SR / numerator / denominator; best sealed OOD SR / numerator / denominator; improvements over same-split baseline; WM errors at 1/5/15; ablation winner; remaining failure; exact artifact/page paths; whether 70/60 was reached. If incomplete, report partial work and blocked jobs. Never leave an unattended refresh process as the only running job while compute work remains.

## 9. Technical references (ideas to evaluate, not copy wholesale)

- One-Shot Transfer of Long-Horizon Extrinsic Manipulation Through Contact Retargeting (2024): contact requirements and geometric retargeting. https://research.nvidia.com/publication/2024-04_one-shot-transfer-long-horizon-extrinsic-manipulation-through-contact
- Composable Interaction Primitives (ICRA 2024): structured sustained-contact primitive composition. https://rthomp17.github.io/publication/2024-05-13-composable-interaction-primitives
- ParticleFormer (CoRL 2025): 3D geometry-centric world modeling and downstream MPC. https://proceedings.mlr.press/v305/huang25c.html
- ORD-WM (Oct 2026 preprint): object-centric SE(3) rigid-motion prediction. https://arxiv.org/abs/2610.23156

**Final scientific principle:** The general method must discover *which contact configuration is useful and how to reach it*, rather than being told that a flip requires a brace. The training object determines surface geometry and actual physics, not task-specific rules. This is the Phase 2.8 contribution we want to test.
