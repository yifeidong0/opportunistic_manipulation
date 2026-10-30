# Phase 2.3 — Contact-Phase Control, Fixture-Aware Play, and Transferable Exploration

**Project:** Opportunistic Manipulation / Cross-Effector World Model  
**Audience:** Claude Code (implementation and experiment instructions)  
**Status:** Proposed next phase; the baselines below are **measured Phase 2.2 results**, whereas all Phase 2.3 improvements and targets are **hypotheses**.  
**Main objective:** Improve both in-domain and unseen-effector closed-loop success, with particular attention to reliable flips and meaningful use of the scene's step, **without introducing cube-specific or YCB-tool-specific action templates**. Build an interface that can be carried directly into Phase 3 with new target objects, goals, and fixtures.

## 0. Deliverables and operating rules

1. Start from the working Phase 2.2 code/checkpoint/library, on a **new branch** (suggested name `oct_30_cross_effector_wm_2_3`). Preserve all Phase 2/2.1/2.2 code, result directories, and published numbers. Record baseline commit SHA and all config hashes. Do not overwrite previous evaluations.
2. Inspect actual repository code, API and test locations **before editing**. Known entry points from the Phase 2.2 log: `play/generic_primitives.py`, `play/effect_library.py`, `planning/skill_mpc.py`, and geometry/tools code such as `assets/tools.py`. Treat these as leads, not guaranteed current API contracts.
3. Produce updated `docs/cross_effector_wm_2_3/{PLAN,DECISIONS,RESULTS,RESULTS_TABLES,FAILURES,RUN_LOG,RELATED_WORK}.md`, machine-readable experimental logs, reproducible configs, seeds, and checkpoint provenance. Build **a new independent artifact webpage** with clear diagrams, videos, success/failure clips, curves and ablation tables, styled like https://play-policy.github.io/; do not overwrite the old page. Refresh the page roughly every 30 minutes while experiments are running; label pending cells explicitly.
4. Run unit tests and short smoke tests before large experiments. Monitor available CPU/GPU, RAM/VRAM, disk, worker count and process health; cap concurrency, checkpoint jobs, and stop/reduce workers if approaching OOM. Never silently skip failed runs or replace them with fabricated numbers.
5. Keep *all* comparisons fair: same test start states, target goals, safety policy, action budget, candidate count unless explicitly ablated, and simulation version. Distinguish simulation control steps from the number of high-level primitives and from wall-clock planning time.
6. Avoid hard-coded object/tool names, cube face indices, selected YCB IDs, step direction in world coordinates, or task-specific `flip`/`yaw` skill families in the **proposed general algorithm**. Diagnostic experiments may use named goals; the algorithm must not inspect these labels. Use geometry, contact relations and task-neutral goal predicates.
7. Human-hand demonstrations/teacher priors, if explored, remain **optional exploration guidance**, not a required trajectory-retargeting subsystem. Test with and without teacher guidance.

## 1. Why this phase is necessary: measured starting point

Phase 2.2 uses a unified object-centric **contact-screw** parameterization, an **effect-indexed library**, a shared ensemble dynamics model, and skill-level MPC. The robot is an xArm7 with a parallel gripper holding a YCB household object as the *effector*; it manipulates a separate 57-mm cube near a 15-mm step. Success is pose error <= 30 deg for three consecutive control ticks. In-domain evaluation comprises four trained effectors (120 trials across three goals); the legacy zero-shot set has five held-out effectors (75 trials).

**Locked reference results (do not mix budgets):**

| Frozen Phase 2.2 configuration | Control-step budget | In-domain success | Held-out-effector success |
|---|---:|---:|---:|
| Library-only, four exploration rounds, about 37k records | 300 | 76/120 = **63%** | 43/75 = **57%** |
| Library-only, three rounds, about 24k records | 300 | 66/120 = **55%** | 50/75 = **67%** |
| Hybrid: shared model + two-round library | 300 | 62/120 = **52%** | 42/75 = **56%** |
| Same hybrid | 400 | 74/120 = **62%** | 49/75 = **65%** |
| Same hybrid | 600 | 78/120 = **65%** | 54/75 = **72%** |
| Simulator selector with **fixed candidate mechanism** | 300 | 83/120 = **69%** | not evaluated |

At 600 steps, the hybrid gets **34/40 yaw90, 34/40 yaw180, but only 10/40 flip90**. At 300 steps, library-only with four rounds gets **12/40 flip90**. More of the same play data saturated: the library-only in-domain result remained 63% when growing from ~37k to ~50k records; held-out performance was non-monotonic. A skill-level parameters-to-terminal-effect MLP was not predictive (about 32 deg vs 33 deg predicting zero for one leave-effector-out test). Unstructured effect-space QD was not better than generic uniform sampling in the limited controlled comparison; a short few-shot calibration pass did not consistently help. Some sugar-box/fork contacts were unreachable; waypoint stall heuristics falsely aborted valid motions. Source-of-truth: prior `RESULTS.md`, `RESULTS_TABLES.md`, `FAILURES.md`, `RUN_LOG.md`.

**Technical diagnosis to test, not assume:** The bottleneck appears to be the *distribution of feasible and useful contact proposals* and *state-dependent execution through contact switches* (especially establishing and maintaining a pivot), rather than simply world-model width. The step is currently present in the scene but is not systematically represented, explored or assessed as a source of mechanical constraint.

### Phase 2.3 hypotheses

- **H1 — Fixture-contact coverage:** Sampling initial configurations and candidate contacts near *geometrically discovered* fixture surfaces/edges increases the fraction and diversity of physically useful target–fixture interactions per simulation step compared with uniformly distributed play.
- **H2 — Contact-phase feedback:** A generic event-guarded execution controller that reacts to observed contact, tilt, slip and force can reproduce rare flips more reliably than fixed waypoint playback, even if the candidate generator is unchanged.
- **H3 — Geometric transfer:** Retrieval indexed by transferable contact relationships (not merely outcome bin) plus explicit effector/scene geometry improves re-instantiation, safety and unseen-effector success.
- **H4 — Efficient new-effector exploration:** An active mixture of transferable experience, uncertainty/coverage-driven candidates and random exploration reaches useful *own-effector* effects in fewer **new-effector** interactions than random play or blind library replay. This must be measured; Phase 2.2 did **not** establish it.
- **H5 — Better contact dynamics, if necessary:** A contact-aware geometry representation or event head improves long-horizon candidate ranking especially at transitions; a larger plain MLP alone is not the default response.

## 2. End-to-end algorithm: preserve one generic pipeline

```text
Given: geometry of the held effector, target object and scene; current observation;
       optionally, pooled play transitions and an effect/contact library

GOAL-FREE PLAY (no target task or prescribed flip skill)
  A. Sample physically valid start states from a mixture of ordinary tabletop
     states and geometry-discovered fixture-near/contact-rich states.
  B. Construct candidate contact-screw motions at target/object/scene geometry.
  C. Score/choose candidates by feasible reachability, contact diversity,
     rare useful effect coverage, transfer confidence, and exploration novelty.
     Keep a nonzero random baseline component.
  D. Execute with a shared contact-phase feedback controller and safety reflex.
  E. Log control-rate transitions + actual contact sequence + terminal effect;
     append to pooled dataset and contact/effect library.

LEARNING
  F. Fit shared cross-effector world model on *train-effector* transitions,
     including no-contact, contact-onset, sustained contact and contact-break.
  G. Maintain an index of measured effects and preconditions for re-instantiation.

GOAL-CONDITIONED CONTROL
  H. Given a task-neutral goal predicate/cost, retrieve feasible records and
     sample additional contact-screw candidates (scene/geometry grounded).
  I. Use library-only, model-only or hybrid scoring to rank candidates.
  J. Execute a short closed-loop segment; observe the contact phase; replan.
  K. Record actual effects, failures, forces and goal satisfaction.
```

**Keep these separations:** (i) play-time exploratory selection vs task-time MPC; (ii) a coarse primitive proposal vs low-level contact-phase feedback; (iii) a stored *measured effect* vs a model *prediction*; (iv) zero-shot control (no target-effector data) vs few-shot adaptation (explicit target-effector data). Do not present the proposed active explorer, geometry encoder or force controller as already implemented.

## 3. Workstream A — Actually use the step: contact-rich play rather than incidental collisions (highest priority)

### A1. General scene and contact geometry

Implement a **fixture-agnostic interface** that derives candidate support surfaces and edge/normal geometry from collision meshes/point clouds/SDFs. The current 15-mm step is simply the first fixture. Store scene-relative coordinates, not `+x` or fixed step dimensions. Enumerate candidate target–environment contacts by closest-point distance and surface normals, and compute feasible relative configurations *without knowing the current task goal*.

Log at every control tick (ground-truth annotations for analysis/training only): target–table, target–fixture (top/side/edge patches), effector–target, and, where meaningful, effector–fixture contacts; world-frame position/normal; normal/tangential impulses or force, signed separation, object pose/velocity, effector pose, and whether contact is sliding, sticking or breaking. If the simulator does not expose some channels reliably, mark them unavailable; **do not invent values**. Avoid leaking privileged simulator-only signals into a controller intended for sim-to-real; define the deployable observation channel separately.

Add **contact-mode descriptors** derived from the actual physical contact graph, e.g. free -> effector-target -> effector-target + target-step -> edge-pivot -> released. These are *observed labels*, not names of action skills. A fixture contact is "useful" only if followed by a substantial target effect or if counterfactual testing indicates the fixture changes the outcome.

### A2. Change the distribution of start states, not just the number of play passes

Retain generic tabletop starts but stratify episode-reset states over:
- target distance to nearest fixture surface/edge (far, within contact reach, near-touching, touching);
- fixture-relative orientation and alignment, including object faces/edges initially facing a fixture;
- stable and physically admissible tilted/on-edge starting configurations (generated **only at episode reset**, not via mid-episode teleportation);
- step height, edge pose, orientation and position within reachable workspace (start with the legacy 15-mm configuration, then perturb continuously); different friction/contact parameter draws if supported.

A **suggested initial mixture for an ablation**, not an asserted optimum: 40% standard table starts, 40% fixture-near, 20% pre-contact/tilted starts. Make the fractions configurable and compare with the unmodified distribution at exactly the same play ticks. Keep the fixture geometries and test starts split from training; no fixed-geometry memorization.

### A3. Generic fixture-aware proposal distribution

Use the existing single `theta = (target surface point, approach tilt, effector contacting face, post-contact SE(3) twist, press depth, optional second leg)` representation. Improve sampling so that contact points and motion directions cover: (i) object contact near a scene edge, (ii) motion into/along/away from constraint normals, (iii) motions that preserve vs break measured environmental support, and (iv) two-leg reach/contact-change/recontact transitions. **Do not add named `flip`, `step_climb` or `pivot` templates**; all proposals must be instances of the same geometric action grammar.

Use local sampled surface patches, candidate contact normals and optional support-point geometry as broad priors. Filter with full robot IK, collision checks and time-to-contact estimates **before** rollout. Preserve reachability diversity: if a side approach is infeasible for a held fork/box, search alternate contacting faces/approach orientations rather than counting an impossible intention as exploration.

### A4. Measure whether the step is genuinely exploited

For fixed play budgets, report: percentage of ticks near the step; actual target–step contact duration; fraction of primitives forming *new simultaneous contacts*; edge-pivot event count; transitions between contact modes; target resting-face changes; rotation >= 45 deg; **safe flips per 1,000 simulation steps**; contact-mode diversity; and replay success of contact events on perturbed starts/fixture poses. Add a **remove-step counterfactual** on a subset of successful fixture-assisted sequences from the same start state, preferably replaying the same commands and then comparing closed-loop outcomes as separate analyses. Mere visual proximity or touching the step is not proof of causal exploitation.

**A-workstream gate:** At equal interaction budget, demonstrate an improvement in **useful fixture-mediated events per tick** and replay success across several seeds, not simply more total contacts. Retain a zero-fixture control and vary the step pose/height.

## 4. Workstream B — Fix flip execution via feedback on contact phases (highest priority)

Build a **generic contact-aware low-level execution layer** below the existing contact-screw primitive; do not require a new task-specific primitive or new goal label. Its behavior should depend on observed physical events rather than time spent at predefined waypoints.

### B1. Diagnose failures first

Replay at least 30 failed and 30 successful attempts from distinct seeds/effectors where available; instrument per-step animations and aligned plots of target tilt, contact patches, forces, tool-target distance, target–fixture distance and commanded/achieved TCP pose. Categorize: (1) unreachable TCP, (2) failed first contact, (3) contact established but lever/pivot not formed, (4) pivot slips/moves, (5) object rotates but falls back, (6) unsafe force, (7) correct intermediate state but poor terminal selection. Report their frequency separately for apple/marker vs fork/sugar box and step-near vs step-far starts.

### B2. Event-guarded execution, no oracle sensor leakage

Add a reusable contact-state executor with phases such as `approach`, `contact_acquisition`, `maintain/slide/rotate under constraint`, and `release/reobserve`; these are *control modes*, not hand-coded tasks. Transitions depend on measurable contact onset, object motion/tilt, contact loss/slip and force thresholds. A controller can slow tangential motion as a pivot forms; regulate approach depth/normal force with a conservative compliant impedance/admittance or bounded force proxy; adjust tangential velocity or contact point to maintain support; and retreat safely when forces exceed threshold. Start with simulation-state diagnostics; run a second **deployable-sensing** ablation using only quantities available from camera, robot proprioception, jaw/gripper feedback, and any actually installed F/T sensor.

Keep the Phase 2.2 45-N *simulated* force reflex and 80-N stop for **legacy protocol comparability** unless a separately documented, justified configuration is tested. These thresholds are *not* safe hardware limits. Prevent spurious stall/no-progress aborts during slow waypoint convergence; use decreasing pose residual and sustained lack of target motion, not raw low TCP speed alone. Annotate whether a flip was **initiated**, crossed a tipping threshold, **completed**, and **retained** through the success hold period.

### B3. Controlled tests and acceptance

First freeze the primitive proposals and library and replace **only** the executor; compare open-loop waypoint, event-based phase switching, and feedback maintaining contact at identical starts/actions. Measure contact maintenance duration, slip rate, force-limit stops, success conditional on first contact, and time/ticks per flip. Then allow fixture-aware exploration and combine interventions in a factorial ablation.

**Primary aspiration:** flip90 >= 60% on in-domain trials at 300 steps and >= 50% on held-out effectors without training on their evaluation trajectories. **Diagnostic gate:** the same-proposal simulator-oracle selector should also show clearly improved flip success (e.g. >= 70% on the easy apple/marker diagnostic), or proposal/physics execution is still limiting. Targets are goals, not prior evidence; do not conceal partial or negative results.

## 5. Workstream C — Transferable effect library, geometry, and MPC proposals

### C1. Upgrade the stored record to preserve *preconditions and contact sequences*

Continue keeping both raw tick transitions and an episode/primitive summary, with a versioned backward-compatible schema. Proposed minimal record:

```yaml
record_id: <unique>
source_effector_id: <train identity; never used as a predictive feature>
geometry:
  effector_points_or_mesh_ref: ...
  target_points_or_mesh_ref: ...
  fixture_patch_refs: ...
initial_state:
  object_relative_gravity: ...
  target_to_fixture_transform: ...
  contact_distances_normals: ...
  target_pose_velocity: ...
primitive:
  surface_contact_point_normal: ...
  effector_contact_patch: ...
  approach_and_motion_twists: ...
  press_depth_and_second_leg: ...
control_trajectory: <sampled action/tick sequence reference>
observed_outcome:
  relative_target_se3: ...
  contact_mode_sequence: ...
  support_edge_or_patch_if_measured: ...
  peak_force: ...
  safety_abort: ...
  effective_motion: ...
  final_goal_independent_effect_bins: ...
provenance:
  scene_variant: ...
  play_seed: ...
  controller_version: ...
```

Save **actual** contact phase sequences and the scene geometry supporting them. No deterministic success label based on a hypothetical unseen goal. Make masks for unavailable channels, units and coordinate frames explicit; add migration tests for old records.

### C2. Contact-conditional retrieval and re-instantiation

Index entries by *effect* AND *contact preconditions*: effector contact patch geometry, local relative normals, fixture proximity and support relation, gravity, reachable pre-contact posture, force/safety. When re-instantiating, solve for an approximate analogous **contact configuration** in the new scene and effector geometry, then perform IK/collision/force feasibility checks. Never merely copy an object-frame TCP transform and assume the contact sequence still exists. Retrieve diverse modes to avoid a large archive collapsing onto common easy yaw motions; stratify by contact-mode transition and effect, and weight repeated records by empirical effectiveness. Count per-candidate `retrieved -> instantiated -> IK-feasible -> first-contact -> useful effect -> target success` rates.

Do **not** repeat the failed one-shot parameter-to-terminal-effect MLP as the primary proposal mechanism unless new evidence shows its state/contact conditioning is sufficient.

### C3. Improve proposals before enlarging the world model

Optionally evaluate spatially grounded contact candidates over **many surface points or patches** (cf. HACMan++), with a cheap learned feasibility/contact likelihood score or purely geometric screen; optimize the continuous motion parameters only on shortlisted patches. First measure with the *existing* world model and existing library. Compare equal numbers of physics rollouts, attempted primitives, and planning wall time. Keep a strictly matched oracle evaluation with the *same candidate pool* to identify whether proposed improvements enlarge physical capability or just rank candidates better. An oracle's value is conditional on its proposal generator, not an upper bound on all possible controllers.

### C4. The world model should predict contact, not just pose (conditional work)

Baseline: retain Phase 2.2's seven-network feedforward ensemble and its existing trained input/output API until precise dimensions are confirmed in code. Train/test the same model on better-balanced transition data before architectural change. Then add small explicit candidate representations, in order of cost:

1. **Contact-event auxiliary heads**: onset/break, target–fixture contact probability, sticking/sliding and force-risk (only if labels reliable); compare rollout *contact event* recall/calibration as well as pose error.
2. **Local geometric conditioning**: effector + target + fixture patches as point sets or sampled descriptors in relative frames; commanded motion represented as per-surface-point displacement, with actual TCP commands retained for execution. Use identical datasets/candidate lists as the baseline.
3. **Optional research stretch**: contact graph/particle GNN only if A–C ablations show a predictive bottleneck; avoid simultaneously changing representation, model size, controller and sampling.

Losses may combine one-step translation/rotation, multi-step rollout, and weighted event/force labels near transitions. **Do not assume bigger models improve control**. Report 1/5/15-step held-out pose error, event precision/recall, error conditioned on contact switches, candidate-pair ranking accuracy, predicted-vs-realized gain, uncertainty calibration and closed-loop success. Avoid treating low average MSE as the decisive metric.

## 6. Workstream D — Demonstrate efficient exploration when a *new effector* arrives

The cross-effector hypothesis requires a fair experiment on **newly encountered effector geometries**. Prior experience is allowed, but new-effector interaction cost is tightly controlled. Keep the legacy five held-out effectors untouched for the **zero-shot** column; if they have already been repeatedly used for development, designate them "legacy held-out" and reserve additional, never-tuned effector geometries as a fresh final test in later experiments.

### D1. Candidate sources and active selection

For a new effector, propose a configurable mixture of:
- `transfer`: replay/re-instantiate physically similar, *contact-condition-compatible* records from other effectors;
- `uncertainty`: candidates in geometric/contact regions with model disagreement or high risk of contact-event prediction error, **subject to reachability and safety**;
- `coverage`: underrepresented **measured contact transitions/effects** rather than the failed purely terminal kNN-QD novelty alone;
- `random`: feasible generic contact-screw samples, always retaining nonzero probability.

A useful **experimental** acquisition score (not a measured formula) is

`score(theta | e_new, scene) = λnov * expected_contact/effect_novelty + λunc * calibrated_model_disagreement + λtransfer * contact_match_score + λfeas * reachability - λrisk * predicted_force_risk - λcost * expected_exec_ticks`.

Verify each term is based on obtainable features and is not trivially rewarded by unreachable motion or uncertain contact non-occurrence. Prefer a two-stage process: feasibility/first-contact screening, then effect/uncertainty prioritization. Implement a fallback to random feasible play when transfer confidence is low. Never learn from the **evaluation** trajectories before reporting zero-shot results.

### D2. Non-negotiable baselines

At **identical new-effector tick budgets** (0, 1k, 3k, 8k, 16k; make them configurable), compare (a) random feasible play, (b) independent effect-QD from Phase 2.2, (c) naive library-seeded play, (d) geometry/contact-matched replay, (e) full active transfer, and optional (f) a teacher contact prior. Run multiple independent play seeds (prefer >=3) and a diverse set of new effectors, **including difficult long/thin and curved tools**. The x-axis must be *own-effector physical interactions*, not total pooled source data. The prior data volume is separately reported.

Metrics: own-effector useful effect bins vs ticks, fixture-mediated transitions vs ticks, **safe reproducible flips** vs ticks, time-to-first-successful-pivot/flip, IK-feasible action fraction, total unsafe stops, and **downstream closed-loop success after exactly N new-effector ticks**. Measure area under the learning/coverage curves, with variability. A higher library bin count from other tools must never be counted as coverage *discovered on the new tool*.

Avoid reusing a single failed few-shot setting as proof that transfer cannot help. If active transfer fails, show **where**: retrieval mismatch, unreachable instantiation, contact failed, or no novel effect acquired. Keep zero-shot, calibration-only, local-latent adaptation (optional), and full fine-tuning as distinct arms.

## 7. Workstream E — Evaluation matrix, experiment order, and stopping rules

### E1. Freeze evaluation before tuning

- Keep the original four in-domain and five legacy held-out effectors, the original starts, three goals (yaw90/yaw180/flip90), cube and 15-mm step **identical** for the historical comparison. Report 200, 300, 400 and 600 **control-step** budgets where relevant; **300 is the primary fixed-budget score**, 600 is a secondary diagnostic. Success = target pose error <= 30 deg for three ticks, with safety-stop outcome reported independently. All rates must include counts.
- Also evaluate **fixture variation** (step translation/rotation/height) and nominal step removal. Split fixture geometries/poses into train and held-out sets. Do not tune a generic algorithm using the names of `flip90` or `yaw180`.
- Record separate yaw90, yaw180 and flip90 scores and per-effector rates, not only an aggregate. Log replans, physics transitions, simulated seconds, planning latency and peak force.
- Use paired initial conditions/seed lists and >=3 independent play-data seeds on final comparisons where compute allows. Bootstrap confidence intervals with pairing or use an appropriate binary paired test. Report uncertainty; no small-cell significance claims.
- Enforce true ablations: `library_only` must remove model scores, `model_only` must set library prior weight to zero, `hybrid` uses both, `oracle` replaces prediction only for the identical candidate pool. Add a config assertion/test to prevent the Phase 2.2 accidentally-hybrid `model_only` failure.

### E2. Sequential experimental gates (do NOT launch every combination at once)

| Order | Change only this factor | First evaluation | Decision criterion |
|---|---|---|---|
| **0. Baseline / instrumentation** | No algorithm changes | Reproduce frozen 300-step metrics and record contact failure taxonomy | Close agreement with archived runs; all sensor/contact channels verified |
| **1. Fixture-aware reset and exploration** | Start distribution + fixture geometry sampling | Equal-tick play; step-contact and flip-effect coverage; library-only MPC | More *reproducible* step-mediated effects per tick, across seeds |
| **2. Feedback executor** | Event-guarded contact execution | Flip90 on easy/hard effectors with **fixed proposals**; matched oracle | Flip reliability and contact persistence improve without more unsafe forces |
| **3. Contact-conditioned library + reachability** | Schema, retrieval, IK re-instantiation | In-domain/OOD 300-step SR; candidate funnel; flip90 | Better feasible-contact-to-useful-effect conversion; no easy-yaw regression |
| **4. Active new-effector play** | Exploration acquisition | Coverage/SR vs 0/1k/3k/8k/16k **new** ticks | Consistent area-under-curve gain over independent random/QD |
| **5. WM upgrade (if needed)** | Auxiliary contact head -> geometry conditioning | Matched candidate ranking, transition recall, 300-step SR | Improvement beyond retrieval/execution alone at equal model/data budget |
| **6. Combine strongest components** | Only independently validated changes | Full fixed protocol + step variation + new-effector curves | Robust gains across seeds and effector types |

**Ablation design:** at minimum `baseline`, `A only`, `B only`, `C only`, `A+B`, `A+B+C`, `A+B+C+D`, optionally `+new WM`; include both `library-only` and `hybrid` for core runs. Never attribute an A+B+C improvement uniquely to the learned world model.

### E3. Target outcomes (aspirational, not guaranteed)

- **Primary @300 steps:** aim for **>=80% in-domain** and **>=70% zero-shot held-out** without exceeding safety limits; if unreachable, diagnose the ceiling and still release rigorous findings.
- **Flip @300 steps:** aim for **>=60% in-domain**, **>=50% held-out**, rather than maximizing only aggregate yaw success. Also measure at 600 steps to separate time limitation from capability.
- **Fixture exploration:** more **useful** contact-mode transitions and repeatable flip/step-pivot effects per 1,000 *play ticks* than equal-budget uniform play; provide several-seed variability and fixture-pose generalization.
- **New-effector sample efficiency:** target a meaningful leftward shift in the coverage/SR curve (e.g., same replayable effect coverage with substantially fewer new-effector ticks). Report effect size and CI instead of asserting success from one tool/seed.
- **Generalization integrity:** no new cube-specialized motion primitives, no object-name switches, no dependence on a fixed step orientation or size.

If the feedback controller helps but the world model does not, **keep feedback and library-only as the strong baseline**. If useful step contact does not improve, revisit initial-state coverage and contact feasibility before training another model. If an oracle with the same proposals cannot flip, fix proposal feasibility or physical execution, not MPC scoring.

## 8. Phase 3 readiness — change the *target object and task*, not just the tool

Design Phase 2.3 interfaces to be independent of cube symmetries, resting face indices and fixed `SE(3)` pose goals. Introduce **target-object geometry** as a first-class conditioning variable, alongside effector and fixture geometry. The planner receives a task-agnostic goal specification: a target pose set modulo shape symmetries, a spatial/region predicate, a desired contact relation, or a sequence of such predicates. The contact-screw generator and executor remain shared.

**Recommended Phase 3 progression (new targets and demands):**

1. **Single rigid target, varied geometry:** rectangular prism/book-like object, cylinder/can, and sphere/ball. Tasks include tip/reorient to a stable support face (where meaningful), roll/translate to a region, and move an object over/against a ledge. Use symmetry-aware distances; a sphere cannot be evaluated by arbitrary yaw90 success.
2. **Vary constraints:** replace or supplement the step with a wall, corner, ledge or narrow passage. Test if the same geometry/contact logic works without special-case parameters. Keep the old cube-step task frozen as a regression benchmark.
3. **Two-contact-phase tasks:** object-to-ledge, edge pivot followed by alignment, or contact switching between table/fixture/held tool; subsequently compose longer-horizon tasks with explicit state/contact goal predicates, not hardcoded action templates.
4. **True cross-factor generalization:** hold out (i) effector shapes, (ii) target-object shapes, (iii) fixture geometry, and (iv) joint combinations. Clearly distinguish unseen effector vs unseen target vs unseen goal vs unseen environment.

Before proceeding: ensure object/fixture meshes load via a common API; the library stores relative contact preconditions rather than cube-face identifiers; dataset schema includes `effector_geometry`, `target_geometry`, `fixture_geometry`; the world-model interface can condition on all three; the target cost supports symmetries and non-orientation region goals; and episodes do not require named YCB tools or fixed cube poses.

**Sim-to-real preparation (design now; hardware later):** Keep a privileged simulator annotation channel distinct from the deployable observation channel. Specify RGB-D object/effector/fixture pose tracking, camera extrinsic calibration, tool-in-gripper calibration, velocity filtering, friction/compliance uncertainty and force/torque sensing **only if actually available** (otherwise use bounded motion, joint-current/proprioception proxies and conservative contacts). Randomize plausible friction, stiffness, mass, contact offset and sensing latency with documented ranges; evaluate state-estimation noise and closed-loop latency. Start eventual physical trials with low-energy fixture-assisted pushing/rolling before aggressive flips, perform a separate hardware safety review, and **never copy simulated force thresholds directly as hardware safety limits**.

## 9. Deliverables for the final handoff and paper narrative

Produce:

- **One figure** for the end-to-end pipeline: scene/effector geometry -> goal-free fixture-aware play -> raw contact transitions + contact/effect library -> shared world model -> contact-conditional proposals -> MPC + event-based executor -> observed outcome/replan.
- **One figure** showing step-mediated contact transitions: start, first tool-target contact, target-step support, controlled pivot, release; illustrate different effectors and an unseen fixture orientation without claiming every sequence succeeds.
- **Four plots**: (1) safe flip90 and other-goal SR vs 200/300/400/600 budget; (2) contact-mode and safe-flip coverage vs play ticks; (3) new-effector coverage and task SR vs *its own* interactions; (4) candidate funnel and failure taxonomy, separated by in-domain and held-out effector.
- **Tables** of matched baseline/ablations, per-effector/per-goal counts, held-out fixture variants, oracle on common proposals, and predictions at contact switches.
- **Failure analysis:** keep negative results, especially QD≈random, ineffective few-shot, contact-model calibration, unreachable poses, false stall, unsafe force. Show both successes and representative failures as short clips.
- **Release-ready artifacts:** all configurations, raw result CSV/JSON, seeds/splits, code SHA, world-model checkpoint links, library provenance and new artifact webpage.

**Paper contribution framing (hypotheses to substantiate):**

> Opportunistic manipulation becomes transferable when the robot represents and retrieves *how contact relationships produce object motion*, rather than storing tool-specific motion scripts. We test whether fixture-grounded, goal-free exploration and contact-phase feedback convert such experiences into reproducible actions across geometrically different effectors, and whether source-effector knowledge measurably reduces the exploration needed for a new effector.

Do **not** claim that the current Phase 2.2 implementation has already achieved active sample-efficient exploration, generalized target-object manipulation, or real-world deployment.

## 10. References informing design (not claims of achieved results)

- Bowen Jiang et al., **HACMan++: Spatially-Grounded Motion Primitives for Manipulation**, RSS 2024. Spatial contact-point proposals and action-parameter grounding, but not our held-object cross-effector contact library. https://sgmp-rss2024.github.io/  
- Zihao He et al., **Scaling Cross-Embodiment World Models for Dexterous Manipulation**, RSS 2026. Robot/hand geometry as particles, particle displacement actions, shared dynamics, unseen-embodiment generalization. Different embodiment variable and task setting. https://arxiv.org/abs/2511.01177  
- **One-Shot Transfer of Long-Horizon Extrinsic Manipulation Through Contact Retargeting**, IROS 2024. Highlights the importance of preserving contact preconditions during retargeting. https://arxiv.org/abs/2404.07468  
- Zongyao Yi et al., **Learning Contact Dynamics for Control with Action-conditioned Face Interaction Graph Networks**, 2025 preprint. Suggests contact-aware predictions and model-based control as a possible *conditional* extension. https://arxiv.org/abs/2509.12151

---

## Immediate instructions to Claude Code

**Start with a code audit and measurement, not a new large model.** (1) Identify the actual contact streams and simulator geometry APIs; (2) reproduce the Phase 2.2 300-step reference on a small deterministic smoke subset; (3) implement step/contact instrumentation and useful-contact metrics; (4) build fixture-aware reset/episode sampling with the *existing* generic primitive; (5) implement and ablate contact-phase feedback with a frozen candidate set; (6) add contact-precondition library retrieval and reachable contact proposals; (7) run the prescribed fair evaluation and targeted new-effector play study; (8) consider geometry-conditioned WM upgrades only if the remaining error is demonstrably prediction/ranking-related. Maintain the new webpage, logs, and safety/resource checks throughout. Close Phase 2.3 with a **decision-backed** handoff for Phase 3, including what improved, what did not, and which geometry/task assumptions still remain.
