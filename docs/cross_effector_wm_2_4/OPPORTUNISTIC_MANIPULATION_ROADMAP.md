# Opportunistic Manipulation: Research Roadmap after Phase 2.3

**Status:** Strategic proposal, 30 October 2026. This is a planning document, not a claim that future experiments have been completed.

## 0. Decision in one sentence

**Do not proceed with another generic-play or bigger-world-model iteration.** First establish whether the failure is due to (i) unreachable/ineffective contact proposals, (ii) inability to complete contact-mode transitions, (iii) poor selection/prediction, or (iv) fundamentally insufficient task geometry. Fix the dominant failure, then prove **cross-object and cross-effector transfer** before expanding to more tasks and real hardware.

### Research question

*Can a robot discover and reuse object–effector–environment contact mechanisms across new tools, manipulated objects and scene fixtures, so that a simple parallel-jaw gripper can perform dexterous manipulation without task-specific demonstrations or manually scripted contact sequences?*

**Scope:** The available effector/tool and fixture are provided; choosing the globally best tool or constructing a fixture is **not** part of the initial paper. The planner chooses how to use what is available.

**Core claim to pursue:** Environment-mediated contact mechanisms, represented through geometric and physical preconditions rather than semantic tool or object IDs, can transfer and reduce the amount of new exploration needed to accomplish new manipulation goals.

**Scientific caveat:** Play-policy + world-model + MPC, contact retargeting, and contact-mode planning each have substantial prior art. The paper must demonstrate a *quantified, useful transfer mechanism* beyond those components. The world model is a candidate ingredient, not an assumed contribution.

## 1. Evidence from Phase 2.3: freeze the baseline

- Library-only, 300 control steps: 72/120 (60%) in-domain, 84/150 (56%) held-out. Hybrid: 73/120 (61%), 82/150 (55%).
- Flip90: 11/40 in-domain and 18/50 held-out, library-only. On hard effectors, 48% of flip attempts get tilted-but-stuck and 28% never tilt.
- Fixture-aware proposals improved useful fixture-event counts (e.g. fork 1.6 to 4.0 per 1,000 play ticks), not completed flips.
- Both tested event-guarded executors hurt matched flip outcomes, including the physics oracle; do not revive them without a changed principle and controlled diagnosis.
- Contact-matched retrieval: a smaller paired comparison went from 36/75 to 44/75 held-out, but the larger combined evaluation is near the prior Phase 2.2 reference. Treat the +11-point result as suggestive, not definitively validated.
- New-effector own-play, at 3k and 16k ticks, did not raise 60-trial downstream success over zero-shot 34/60.
- New 80 x 50 x 40 mm prism: 22/60 all-goal success, flip 0/20 after four effectors each with 16k ticks. This is a first generality warning, not proof that transfer is impossible.

### Nonnegotiable experimental rules

1. Preserve the Phase 2.2/2.3 baselines and exact evaluation scene seeds. Use separate branch and experiment directory.
2. Primary result at 300 control steps; report 600 steps separately as a diagnostic. Report numerator/denominator and confidence intervals.
3. Frozen initial states, fixed candidate budgets and equal simulation time for matched ablations. Prefer paired per-start comparisons with seed clustering.
4. Algorithm inputs: geometry, contacts, state/action history, dynamics-relevant properties; never condition on a semantic object/tool name or an explicitly named 'flip' template.
5. Keep model-only truly model-only. Do not silently let library retrieval or simulator scoring leak into that baseline.
6. Track both success and controlled safety (peak force, impulse, contact slippage, timeout, fall, unrecoverable jam). Distinguish reset/play oracle state from deployable observations.

## 2. Phase 3A (first 1–2 weeks): identify and fix the dominant controllability bottleneck

### 3A.1 Paired oracle ladder: the decisive experiment

Use identical held-out starts for hard cube-flip effectors and prism-flip. Compare:

| Arm | Candidate source | Selector | Controller | Diagnostic |
|---|---|---|---|---|
| A | Frozen 2.3 proposals | Existing retrieval | Existing primitive | Realized baseline |
| B | Exact same proposals | Full simulator outcome oracle | Existing primitive | Maximum ranking headroom |
| C | Search over a richer generic contact/action space | Full simulator outcome oracle | Existing primitive | Proposal-space headroom |
| D | Same as C | Full simulator oracle | Contact-compatible local optimization / continuation | Control headroom |
| E | Same as C/D | Deployable model/retrieval MPC | Same controller as D | Model/selection gap |

A→B large: improve ranking/world model. B→C large: improve proposal generation and geometric reachability. C→D large: improve control and contact-mode continuation. A–D all fail: audit environment geometry, friction, contact model and feasibility before more learning.

Do not use a privileged success oracle in actual headline inference; it is a diagnostic upper bound only.

### 3A.2 Mechanism-level instrumentation

For every attempted object reorientation record:
- Initial/actual object–fixture contact patch and relative normal/sliding velocity;
- Object angle θ about the instantaneous support axis, angular velocity dθ/dt, and whether sustained rotation is achieved;
- Object center-of-mass projection relative to support feature and signed geometric progress toward a change of stable support;
- Effector contact patch, commanded relative twist, contact normal, impulse, feasible torque moment about support, clearance, IK/robot collision status;
- Discrete event trace: free, first fixture contact, sustained support, pivoting/rolling/sliding, jam, face/support change, fallback;
- Failure tag: no reach, missed contact, no tilt, tilted/stuck, wrong face, fallback, force stop, model ranking error.

Some force/contact channels are missing in current logger: repair robot–fixture contact channels if accessible, and explicitly mark unavailable tangential force estimates instead of inventing ground truth. Use simulator privileged channels for diagnostic analysis only.

### 3A.3 Improve action *parameterization*, not a named flip controller

Replace or augment fixed motion chunks with **contact-relative candidate actions** defined by a pair of surface patches and a desired relative twist/wrench envelope, duration and force limits. Condition them on estimated support/contact modes. Generate (a) contact acquisition, (b) constrained motion along a feasible support manifold, and (c) release/transition *as generic contact events*, not task-specific named flip templates.

Use local geometry, surface normals, curvature, moment arm and center-of-mass relation to propose pushes capable of creating net torque about a supporting feature. Critically: **do not automatically slow down when tilt starts**; measure if a slow-down removes the torque needed to cross the metastable configuration. Optimize contact-compatible action continuation rather than overwriting commands with unvalidated event guards.

If a simple constrained, task-independent contact optimization reaches a high physics-oracle success rate, it can supply rare positive examples for later goal-free data collection; account for this bootstrapping budget and keep it out of no-teacher/no-prior ablations.

### Exit criteria (pragmatic thresholds; adjust after oracle feasibility study)

- Diagnostic oracle B, C, D measured for at least 2 hard cube effectors and prism with matched starts.
- Correct failure mechanism supported by traces, not inferred merely from contact counts.
- One improved action family yields a **material** flip gain under matched seeds, e.g. +15–20 percentage points absolute on at least two effectors without increased safety violations.
- If C/D cannot outperform B, stop investing in controller complexity and reassess physical reachability/fixture shape.

## 3. Phase 3B (weeks 3–6): transferable interaction representation

**Core hypothesis:** A record of a useful interaction should describe what geometric/dynamic contact conditions made the effect possible, not the identity or full pose of the source tool/object.

### Proposed representation

Interaction record r:

- Object geometry `O`: metric surface patches (point, normal, tangents, local curvature/shape descriptors), scale, approximate mass/inertia, pose;
- Effector geometry `E`: reachable effector patches, pose, clearance/sweep, attainable approach/twist and normal force limits;
- Fixture geometry `F`: support surfaces/edges/corners, relative pose, normals, local geometry, friction estimate or class;
- Preconditions `C_pre`: object–fixture and effector–object patch relation, signed separations, available torque arm, contact-mode/probability and reachability;
- Action `A`: relative effector/object contact twist + force/impulse/duration envelope, not raw source-specific joint values;
- Outcomes `C_post`, `ΔT_object`, velocities, success/safety indicators, uncertainties and contact-mode transitions.

Use local, SE(3)-equivariant coordinates where sensible; normalize distances by characteristic object dimensions and forces/torques by gravity-scaled quantities when available. Do **not** assume geometric normalization alone transfers friction, mass distribution or dynamic effects. Estimate or condition on them explicitly.

### Transfer retrieval and proposal

1. Extract scene contact patches from mesh/point cloud, and possible local support axes.
2. Query records by contact-precondition compatibility in object–effector–fixture relations.
3. Warp contact points through local geometric correspondence; reject mappings violating signed distance, surface-normal alignment and stable contact requirements.
4. Run robot IK, approach/sweep collision and force feasibility tests **before** learned scoring.
5. Use transferred records as a proposal prior. For unseen geometry, generate additional generic geometry-aware candidates; do not force a false correspondence.
6. Execute a short chunk, reobserve contact state and update plan.

### Dataset design

Start with four manipulated objects, not 15: (i) original cube, (ii) asymmetric rectangular prism, (iii) broad/thin box-like object, (iv) curved or irregular rigid object. Add a fifth object only if needed for a genuinely different contact topology. Cross two fixture families (step/edge, wall/corner) and at least two qualitatively different effector geometries. Use leave-one-object-out and leave-one-effector-out, **plus** simultaneous leave-one-object-and-effector-out.

Balance source data by contact mechanism, not simply task label: free push, fixture sliding, edge-supported rotation, rolling, stable contact replacement, release, fall/jam. Report the **transfer fraction**: how many retained records satisfy target preconditions and produce controlled outcomes.

### Critical ablation

`No source library` vs `raw source-space trajectory retrieval` vs `effect-only retrieval` vs `contact/geometry-conditioned transfer`; same test-time simulation budget. Run `new-object own play = 0, 1k, 3k, 8k, 16k` where meaningful.

**Exit criterion:** improve the prism's 0/20 flip result by a substantial margin, on additional matched trials; show improvement on at least one other held-out manipulated object. If the method only transfers between box-shaped objects, narrow the paper's claim honestly.

## 4. Phase 3C (weeks 6–10): knowledge-guided play and whether the world model earns its place

Do **not** optimize `fixture event count` as the end objective: Phase 2.3 already shows it is a weak surrogate. Optimize **useful controllable contact-mode transitions** and the marginal value of new records for previously unsuccessful test starts.

### Targeted data acquisition

For a novel effector/object, start with transfer-matched proposals, add bounded exploration in uncertain contact directions, and prioritize events with:
- Uncertainty about conditional outcome or feasibility;
- Large changes in object pose, stable support contact, or reachable contact-mode graph;
- High potential to complete previously failed object transitions;
- Safety and reachability safeguards.

Prefer *informative negative* samples (jam/fallback/slip near successful regimes), not only rare positive flips. Use causal diagnostic replay: test if a collected transition actually increases held-out success after the same additional data budget.

### World-model decision gate

Before adding a bigger model, measure on held-out contact modes:
1. Top-k proposal ranking accuracy compared with simulator oracle, especially conditioned on no-tilt vs jam vs success;
2. Event probability calibration (contact established, pivot sustained, support switch, fall, force-stop), next-object-pose and velocity error;
3. Prediction error on unseen effector geometry and manipulated objects;
4. Actual closed-loop benefit of world-model MPC over contact-conditioned library retrieval at equal candidate count and planning wall time.

If ranking is weak while oracle outcomes show high candidate diversity: train a **contact/event-conditioned structured dynamics model** predicting object SE(3)/twist and contact-transition probabilities with uncertainty. Include geometry and action contact descriptors; use short-horizon event-aligned MPC with replanning, and optimize safe progress to the object-goal. Consider a dynamics ensemble rather than defaulting to a larger pixel/video model.

If learned model still offers no gain: **do not force world modeling into the core claim**. The paper can instead be about contact-transfer priors, active exploration and feasible contact-mode planning. Keep the world model as an evaluated optional component.

### Learning-curve ablations

Cross-effector source data helps new play only if it improves **downstream performance per newly collected interaction**. Plot success vs new-play ticks for: random-safe; QD without source; source-seeded; source + uncertainty-guided; source + geometry/mode-guided. Report area under the learning curve and final success, not contact-event coverage alone. Do not claim efficiency if only intermediate-event statistics improve.

## 5. Phase 4 (months 3–5): expand to opportunistic dexterity tasks

Add tasks gradually, not all at once. Each benchmark should contain a specific necessary non-gripper resource, controlled comparison without it, and a transfer split:

1. **Fixture-assisted reorientation:** cube / prism / curved rigid object; step vs corner vs edge; yaw and support-face change. Establish cross-object transfer first.
2. **Constrained extraction and reorientation:** thin plate or bar partially enclosed in a narrow slit / under an edge; obtain purchase, pull partially out, pivot or regrasp to precise target. Tests a **sequence of distinct contact modes**.
3. **Tool-mediated remote manipulation:** object beyond gripper reach or inside a narrow space; use an available object held in the jaw as pusher/hook/rake, followed by repositioning using the fixture. Tests tool geometry and sequential effectors.

Use the hard large-ball-up-step task as an optional fourth task **only after** stable planar/edge-contact transfer: its rolling and dynamic contingencies can distract from the scientific question too early.

### Baselines and generalization axes

- Bare jaw / no usable fixture or tool (accessibility ablation, not always a fair performance competitor);
- Source-trajectory retargeting with only geometrical correspondence;
- Primitive library effect-only retrieval;
- Contact-aware library without model;
- Model-only MPC with proposal-budget match;
- Proposed full method;
- Physics oracle (diagnostic bound only).

Evaluate across held-out **object geometry, effector geometry, fixture pose/shape, friction/mass, goal, and combinations**, with a primary zero-shot condition and limited own-data adaptation. Fix object and fixture selection before observing results.

## 6. Phase 5 (months 4–7): real xArm7, not just simulation

Start with a rigid 3D-printable box/prism and modular step/corner. Then one everyday object and one YCB-like tool shape. Use the xArm7 + simple parallel-jaw gripper, RGB-D/object tracking, measured geometry, conservative force/speed limits, and mechanical safeguards. Audit visual occlusion, collision clearance, friction coefficient mismatch and loop latency. Simulated 80-N thresholds do not directly establish safe hardware force limits.

Collect pilot trajectories; calibrate sim/contact regimes; only then freeze ≥20–30 varied-start real-world trials per main condition (more where statistical resolution requires it). Report the gap to simulation, action/planning latency, recoveries, interventions, and failures. Add a vision-only/deployable-state ablation distinct from privileged contact measurements.

Real demonstrations should show *the simple gripper doing something the same setup cannot do without an external contact/tool*; avoid demonstrations reducible to ordinary push-grasp-place.

## 7. Proposed milestone schedule and stop rules

| Time | Deliverable | Proceed only if ... |
|---|---|---|
| Days 1–3 | Reproducible matched oracle ladder and diagnostic clips | Bottleneck identified with evidence |
| Week 1–2 | Generic contact-compatible proposal/control improvement | Reliable improvement on hard cube and/or prism, not just event counts |
| Weeks 3–6 | Cross-object contact record + reachable retargeting | Positive leave-one-object-out transfer, including a support-mode change |
| Weeks 6–10 | Active knowledge-guided new-effector play; model value gate | Downstream adaptation faster than no-prior at matched interaction budget; model retained only if useful |
| Months 3–5 | ≥3 task-family benchmark across held-out geometry/fixture/tool | Transfer beyond a single flip setup |
| Months 4–7 | Real simple-gripper demonstration + robust evaluations | Repeatable contact-rich successes under deployable sensing |
| Months 6–9 | Full ablations, figures, writing, public benchmark/code | A defensible causal story rather than a collection of components |

**Stop rule 1:** If a physics-based search with richer actions still cannot complete prism reorientation, investigate object/fixture physical feasibility and correct the benchmark; do not use more play as a substitute.

**Stop rule 2:** If a method increases contact coverage but not unseen-task success, downgrade it to an instrumentation/exploration result, not a key contribution.

**Stop rule 3:** If a world model cannot improve selection over a matched library or simple heuristic, remove it from the headline method and simplify the paper.

**Stop rule 4:** If transfer holds only over similar cuboids, publish that bounded scope or introduce a demonstrably different geometric transfer mechanism before claiming generality.

## 8. Paper contribution structure (conditional, not yet established)

- **C1:** A transferable representation of object–effector–environment interaction preconditions, effects and contact-mode transitions.
- **C2:** Transfer-conditioned active play that efficiently discovers reachable manipulation effects with new effector/object geometry, evaluated by downstream gains rather than event counts.
- **C3:** Receding-horizon contact-mode-aware execution/planning using environment constraints; a learned conditional model only if ablations prove it helps.
- **C4:** Benchmark and hardware results demonstrating contact-rich tasks otherwise unavailable to a bare parallel-jaw gripper, with held-out effectors, objects and fixtures.

Not every contribution has to survive. Strong papers prove 2–3 core contributions rigorously; weak papers accumulate five unvalidated modules.

### Related work to benchmark against (verified public sources)

- PlayPolicy / Dexterity from Supervised Play (2026): https://arxiv.org/abs/2610.22340 — autonomous play, world model, play-guided MPC. **Do not claim this pipeline alone is novel.**
- One-Shot Transfer of Long-Horizon Extrinsic Manipulation Through Contact Retargeting (2024): https://research.nvidia.com/publication/2024-04_one-shot-transfer-long-horizon-extrinsic-manipulation-through-contact — contact-prerequisite retargeting.
- HiDex / Enhancing Dexterity via Hierarchical Contact Exploration (2023): https://doi.org/10.1109/LRA.2023.3333699 — hierarchical planning over object motion, environment contact modes and robot contacts.
- LAC-WM (ICML 2026): https://lacwm.github.io/ — cross-embodiment world modeling via latent action representation.
- GRAFT (CVPR Findings 2026): https://openaccess.thecvf.com/content/CVPR2026F/html/Lin_GRAFT_Graph-Based_Affordance_Transfer_via_Part_Correspondence_CVPRF_2026_paper.html — geometry/part-based contact correspondence for zero-shot transfer.

## 9. Immediate handoff to an implementation agent

**Next single ticket:** `P3A_ORACLE_LADDER_AND_PIVOT_FAILURE_MECHANICS`.

1. Branch from the frozen Phase 2.3 baseline; do not modify archived numbers.
2. Select hard cube-flip and prism-flip held-out starts; seed/pair all conditions.
3. Fix contact and angular-progress logging (including explicit unavailability declarations).
4. Run original proposal-set selection versus full simulator oracle (A vs B).
5. Implement geometry/reachability-based *generic* contact-relative candidate family; rerun with full oracle (C).
6. Where proposal feasibility exists, test continuation/local optimization (D) without the rejected slowing and reacquisition executor.
7. Publish failure clips, candidate funnel, success counts, safety, and per-step plots, plus a clearly argued next bottleneck.
8. **Do not implement a new world-model architecture, train a bigger model, expand to 15 objects, or start sim2real until this gate produces a decision.**
