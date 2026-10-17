# Sequential Object-as-Effector Manipulation

> **Status:** New research branch / research-plan draft (17 October 2026)  
> **Scope:** Rebuild the research code cleanly while reusing ManiSkill and selected general-purpose utilities from the previous Opportunistic Manipulation project.  
> **Provisional paper title:** *From Task Effects to Tool Affordances: Sequential Object-as-Effector Manipulation*  
> **Alternate title:** *Borrowed Dexterity: Sequential Manipulation with Everyday Objects as End-Effectors*

## 0. Executive decision

Build a **three-task ManiSkill benchmark first**, with physically meaningful multi-stage rigid-object manipulation. The tasks should establish that different stages demand **complementary contact capabilities**, making everyday objects useful as temporary robot end-effectors.

The intended chain is:

```text
Natural-language goal + structured scene / object B geometry
      |
      v
Agent: task decomposition into semantic manipulation stages
      |
      v
Object-B-centric physical interaction specification for each stage
(contact regions, target state transition, motion/twist, force/wrench
 direction or feasible set, temporal phases, environmental constraints)
      |
      v
Candidate everyday object A (tool) + accessible surface analysis
      |
      v
Joint tool selection + task-oriented grasp selection
(preserve/expose the selected functional surface, transmit load,
 maintain reachability and robot/tool/environment collision clearance)
      |
      v
Grounded motion/contact execution in ManiSkill
      |
      v
Verify observed effect on B; continue / replan next stage
```

**Do not optimize tool acquisition or switching cost in v0.** In the first experiment, optimize *feasibility, stage/full-task success, task accuracy, robustness,* and *executability*. Tool switching is permitted when beneficial or necessary, but **not forced by a scripted choice**. The same pipeline should also be able to select a single tool for every stage if physics warrants it.

**Do not build a universal camera policy, VLA, human-video reconstruction, or sophisticated contact diffusion model before the three benchmark tasks are validated.** The initial evidence should come from oracle simulation, contact/force constraints, and actual rollouts.

---

## 1. Motivation and research story

### 1.1 Central question

**Can a robot reason from a desired physical effect on a target object to a succession of suitable *object-as-effector* contacts, using ordinary available objects and their task-conditioned grasps to achieve multi-stage dexterous manipulation?**

The robot is equipped with a simple parallel-jaw gripper. It is not restricted to using the gripper itself to contact the target. Instead, grasping an object changes the geometry and contact-wrench capability of the effective end-effector. Different stages of a target object's manipulation may require different end-effector affordances (e.g., a narrow hook for pulling through a slit, followed by a broad planar contact to turn and align the object).

The research goal is *not* classical tool recognition or tool-category classification. It is **object-centric, physically grounded tool-and-grasp inference from stage requirements**.

### 1.2 Two motivating settings

- **Opportunistic object use:** A robot already holds object A and realizes it can also perform a secondary manipulation on B. This is an important motivating example, but the first benchmark does not need to optimize path detours or action economy.
- **Deliberate sequential effector selection:** The robot chooses different everyday objects as effectors for different manipulation stages of B. This is the **primary focus of the new branch**.

The system may additionally exploit static environmental contacts (table, rail, wall, fixture) whenever they naturally support the target effect. Environment contacts should be represented explicitly as constraints rather than built-in stage names.

### 1.3 Connection to prior Opportunistic Manipulation experiments

The previous project used four tasks and a Stage-3/Stage-4 selection-and-contact-proposal pipeline. Useful observations to preserve as motivation, **not as inherited experimental results**:

- **Continuation matters:** MugSwitch demonstrated cases where locally inexpensive behavior loses to choices preserving a better downstream task state.
- **Physical strategy crossovers exist:** CoffeeLever showed different preferred modes as actuation load changes; MugSwitch changed preference as layout changes. CupCoaster lacked a crossover over tested parameters.
- **Fixed templates limit expressivity:** In the prior Stage 4 Track-B CoffeeLever experiment, the best observed candidate was outside four hand-designed contact templates in **28/60 scenes**. This was an observation among sampled candidates, not proof of the global optimum.
- **Learning a value model alone is not enough:** Contact-conditioned physical features helped in some splits, but prior out-of-distribution calibration and video-derived physical beliefs were weak. A newer project should **not** inherit the old learned strategy selector as its central contribution.
- **A learned continuous contact proposal inside fixed mode labels remains biased:** The previous proposer collapsed mostly to one mode. The new representation should put task effects and geometric affordances *before* the discrete tool labels.

The new branch **restarts task and method design** rather than extending old four-task scores. Reuse only infrastructure that demonstrably reduces development burden.

### 1.4 Intended single contribution

**A physically grounded stage-to-affordance interface that jointly selects (i) a tool object's functional contact surface and (ii) a grasp that keeps that surface accessible and mechanically useful.**

Task decomposition and agent reasoning create *hypotheses*. The central technical component is what turns those hypotheses into **tool-independent, testable interaction constraints** and uses them to retrieve/ground unfamiliar physical objects and grasps.

Potential specific novelty to investigate:

> **Stage-conditioned affordance matching**: infer the target-centric physical effect needed for a stage; evaluate whether a previously unseen tool geometry, together with a feasible grasp and robot/environment configuration, can realize that effect; select an executable contact without reliance on tool names or stage-specific scripts.

This is a **hypothesis**, not yet an established publication novelty. Language-model task decomposition, tool affordance selection, force-aware grasping, and tool-use learning all have precedents. Results must show that the *combined physical interface*, especially **joint tool + grasp + contact geometry grounding**, is measurably better than semantic tool selection, shape retrieval, or independent grasp planning.

### 1.5 Deliberate exclusions

- No action/switching-cost optimization in the initial study.
- No general tool manufacturing or flexible/deformable tools.
- No full rigid-body inverse dynamics identification from one RGB video.
- No assumption that language-model-predicted force magnitudes are ground truth.
- No assumption that a generator can invent physics simply by reasoning.
- No ACT/DP/VLA until grounded tool/contact selection is validated in simulation.
- No claim that a parallel-jaw gripper matches a multifinger hand in intrinsic dexterity. We evaluate **task-specific functional manipulation capability**.

---

## 2. Three-task benchmark: build this first

All tasks must involve a **target rigid object B**, a clutter-free but physically meaningful set of candidate **everyday rigid tool objects A_i**, and a parallel-jaw robot. Each task has **at least two semantic/physical stages** that can be checked from B's measured state. An optional free-space/table/wall contact is permitted. At evaluation time, the robot is not handed the names of the correct tool(s).

### Task 1 — `SlotExtractAlign-v0` (flagship; pull -> rotate/align)

**Scene:** A thin rigid target B (small rectangular tray, handle-less block with an accessible catch lip, or compact part) is partly located in a narrow channel. Its rear-facing lip/notch is reachable from a slit but the bare gripper fingers cannot make the required stable pulling contact without collision. A separate precision docking zone requires B to be yaw-rotated and aligned after extraction.

| Stage | Target-B-centric requirement | Useful but not mandated affordance |
|---|---|---|
| 1. Extract | Move B along channel exit axis by distance `d`; required contact produces positive axial pull, with clearance to fit the slit and catch/engage a feature | Thin hook or curved-ended implement capable of engaging the rear lip |
| 2. Rotate and align | Achieve target planar pose `SE(2)` within position and yaw tolerances; stable lateral push / tangential moment, low off-axis disturbance | Flat/wide pushing surface, suitable rod side, or other object face |

**Physical design details:** The channel constrains lateral motion. The pull target is a real contact feature, not an invisible joint or a force teleporter. Once out of the slot, B becomes planar movable. Align B within a bounded target zone. Include distractors that look semantically promising but are too thick to enter the slit, too weakly grasped to transmit pull, or too rounded to support precision alignment.

**Minimum v0 scene:** Procedural B and 4–6 procedural tools (one slender hook, one rod, one flat pusher, one spatula-like shape, plus distractors). Move to scanned everyday meshes after mechanics are verified.

**Key tests:** Required hook clearance, engagement geometry, tool grasp exposure, tool switching vs one-tool strategy, and end-to-end manipulation success.

### Task 2 — `EdgeLiftAndSeat-v0` (wedge/tilt -> pivot/seat)

**Scene:** A thin rigid target plate or board B lies nearly flush against a table inside a shallow surround; it must be raised/tilted to clear a shallow retaining lip and ultimately seated at a specified angle/pose against a fixed support or into a receiving slot. A direct parallel-gripper grasp from the starting state is blocked by the surround. The motion is a genuine rigid-body contact problem, not a scripted flip.

| Stage | Target-B-centric requirement | Useful but not mandated affordance |
|---|---|---|
| 1. Initiate lift/tilt | Introduce upward rotation or separation about a physically available support edge, within a very small edge clearance; keep B stable | Thin wedge/spatula edge or narrow lever-like surface |
| 2. Controlled pivot/seat | Generate controlled moment about support and then press B toward a target support/contact configuration | Wider, more stable pushing/contact face, rod or appropriate object face |

**Physical design details:** Limit upward wrench and table penetration; enforce rigid contact and friction. Vary lift clearance, mass/COM, support position, and slot tolerances. If a single tool can solve both stages, that is a valid policy outcome; construct cases where tool complementarities are naturally present, not forced by evaluator logic.

**Why different from Task 1:** The first stage requires **separation/rotation about a support**, not axial pulling. The second stage requires controlled 3D orientation and support engagement, rather than simple planar alignment.

### Task 3 — `RecessedDialAndSlide-v0` (torque -> constrained translation)

**Scene:** A rigid disk-like target B with an offset contact tab sits in a shallow keyed recess/guide. It initially has an angular misalignment that prevents it from entering the outgoing guide. After turning to a known angular window, B can translate along a narrow guide into a terminal recess. The slot geometry and keyed feature create *physical* coupling between rotation and subsequent translation; do **not** teleport/unlock an object when the evaluator detects an angle threshold.

| Stage | Target-B-centric requirement | Useful but not mandated affordance |
|---|---|---|
| 1. Rotate in recess | Achieve target yaw/angle with sufficient tangential torque; access through a narrow opening and avoid outward translation | Thin rod/pointed contact or small hook engaging target tab |
| 2. Translate/seat in guide | Push B along an allowed axis, constrain lateral error, preserve orientation so it slides into end pocket | Broad planar pusher, straight-ended object or a suitably oriented tool face |

**Physical design details:** Build a physically realizable rail / disk / guide with collisions and known small clearances. Test that B can genuinely move under contact forces; no evaluator-only state transitions. The stage split can be proposed by an agent, but object-goal constraints are derived from real guide geometry.

**Why different:** Rotational force/moment transfer around an embedded target followed by a constrained linear insertion. Tests whether the stage representation handles articulation-like motion constraints *without* changing to a full articulated-object benchmark.

### 2.1 Benchmark quality gates (MUST pass before model work)

For every task:

1. **Physical validity:** With privileged-state/oracle tool poses and physically applied contacts, each stage can complete in the simulator. No object teleport, external impulse shortcut, collision-disable trick, or stage-dependent magic state change.
2. **Stage necessity:** There are initial states where the first stage materially enables the second. Goal checks depend on measured target state, not a hardcoded action sequence.
3. **Affordance diversity:** At least two distinct candidate-tool geometry families are useful across the *task distribution*; tool identity is not a fixed constant answer across all randomized scenes.
4. **Evidence for switching:** There exist seeds where a two-effector policy outperforms the best physically tested one-effector policy in task success or precision **under comparable action/search budgets**. Not all seeds need to require switching.
5. **No semantic shortcuts:** Randomize tool appearances/names independently of contact geometry; use physically plausible distractors.
6. **Robust physics:** Re-test representative trajectories under solver-step changes, modest friction/mass perturbations, and ideally CPU/GPU backend agreement where practical.
7. **Reproducibility:** Deterministic seed manifests, per-stage measured state transitions, contact diagnostics and replayable videos.

**Stop/go decision:** If two or more tasks cannot produce meaningful geometry-conditioned tool preferences and working oracle rollouts, revise the task physics before writing the agent or training RL.

### 2.2 Evaluation splits

- **Training:** Procedural variations in target geometry, friction/mass, guide clearance, target pose and candidate tools.
- **Seen-shape / unseen-instance:** Different sizes and physical parameters for familiar affordance families.
- **Unseen-shape / seen-function:** Held-out scanned meshes with analogous functional surfaces (e.g., new thin hook geometry).
- **Cross-function distractors:** Semantically related but geometrically incapable tools, and geometrically viable objects with misleading semantic labels.
- **Counterfactual stage order/goal:** Change goal orientation or stage conditions so the previously best tool or contact face may change.

Split by **object identity/mesh family and scene seed**, not by rollouts from the same initial configuration.

---

## 3. Everyday object assets: realistic diversity without breaking physics

### 3.1 Recommended asset strategy

| Tier | Source | Purpose | Main caveat |
|---|---|---|---|
| 0 | Procedural convex/compound rigid bodies (rod, hook, wedge, flat pusher, key-like tab, L-shaped part) | Validate actual task mechanics and grasp/contact planning rapidly | Designed shapes are insufficient to claim open-world generalization |
| 1 | **YCB through ManiSkill's asset loader** | Ready-to-load everyday objects with existing simulation integration | Limited coverage of specialized effective contact shapes |
| 2 | Curated additional rigid household-object meshes (e.g., Objaverse or other appropriately licensed meshes) | New geometries, true held-out shapes and distractors | Mesh quality, licensing, scale, mass and collision decomposition must be checked |
| 3 | Real 3D-printed or sourced everyday objects matching selected assets | Sim-to-real trials | Calibration, available hardware and safety |

**Important:** ManiSkill's built-in documented `get_actor_builder(..., id="ycb:<id>")` loading path is for YCB. Other mesh collections are **not assumed to be automatically compatible**; build a custom mesh-to-ManiSkill ingestion/conversion script using SAPIEN actor builders and validated convex collision approximations.

### 3.2 Asset manifest format

Every tool instance should have metadata **derived from geometry and calibrated physics** rather than a magical ground-truth tool category:

```yaml
asset_id: ycb_or_custom_id
source: procedural | ycb | curated_mesh
mesh_visual: path_or_null
mesh_collision: path_or_null
unit_scale: 1.0
mass_kg: 0.12
friction:
  static: 0.7
  dynamic: 0.5
geometry:
  bbox_m: [0.22, 0.035, 0.015]
  candidate_surface_patches: []   # auto-computed, optionally reviewed
  openings_or_hooks: []           # geometric candidates, not privileged labels at test
legal_grasp_regions: []
split: train | test_shape | test_category
license: verify_before_redistribution
```

Potential features: local curvature, surface normal, support area, thickness/cross-section relative to gap, hook capture geometry, lever arm length, graspable region and expected load path. Calculate from meshes and collision geometry where possible; optional manually reviewed surface annotations are allowed only for benchmark construction, and must not be leaked as test-time oracle selections.

### 3.3 Sanity checks

- Scale and units; orientation and mesh watertightness; center of mass and inertia.
- Stable rest poses and plausible mass distribution.
- Convex decomposition small enough for fast rigid-body simulation but not so coarse that hooks and narrow edges vanish.
- Tool/tool and tool/target contact margins at intended slits and corners.
- Friction-material sensitivity; no artificially extreme friction merely to make a desired result work.
- Keep a curated allowlist of simulation-ready everyday objects before promising large-scale diversity.

Useful sources:
- ManiSkill [custom task introduction](https://maniskill.readthedocs.io/en/latest/user_guide/tutorials/custom_tasks/intro.html)
- ManiSkill [loading actors and articulated objects](https://maniskill.readthedocs.io/en/latest/user_guide/tutorials/custom_tasks/loading_objects.html)
- ManiSkill [advanced features, heterogeneous assets and contacts](https://maniskill.readthedocs.io/en/latest/user_guide/tutorials/custom_tasks/advanced.html)

---

## 4. Proposed method

### 4.1 Two interfaces, not a collection of hard-coded tool primitives

**Interface A: semantic manipulation stage -> object-centric physical requirements.**

Agent inputs (first MVP):

```text
- Overall task instruction and desired final state of B
- Structured scene description (B pose, mesh/semantic geometry, nearby fixtures)
- Static environment constraints (slit/slot/rail planes, widths, obstacles)
- Relevant target object B material/physical envelope (optional uncertain parameters)
- Measured result of earlier stages (for later planning)
```

The agent must output **what must physically happen to B**, not a tool name or a fixed robot EE trajectory.

A stage spec should include:

1. Stage objective and checkable target-B state transition (`SE(3)` target, guide coordinate, yaw interval, support/contact state).
2. Allowed target contact regions and accessible normals; regions may be coarse or uncertain.
3. Desired target twist/motion direction with temporal phases (`approach/contact/engage/translate/settle/release`).
4. Target-centric interaction constraints: force direction, admissible contact wrench cone or feasible range, moment direction/axis, and qualitative phases. **Exact Newton values are not hallucinated by the agent.**
5. Geometric constraints: aperture, tool cross-section upper bound, reach directions, contact clearance, collision-exclusion volumes, required edge/feature engagement.
6. Stop condition / verification observation.
7. Uncertainty/unknowns requiring simulator validation (coefficient of friction, breakaway force, exact contact point).

**Interface B: stage requirements + tool meshes -> candidate tool/contact/grasp configurations.**

Do **not** independently pick a tool by name and then take a generic top grasp. Jointly consider `(tool geometry, functional patch, grasp, tool pose at contact, environment clearance, contact force transmission)`.

### 4.2 Object-B-centric force / motion representation

Let B's state be `x_B`, and for stage `k` require a state transition `g_k` and a set of physically admissible contact effects:

\[
\mathcal{R}_k = (g_k,\mathcal{P}^{B}_k,\mathcal{V}^{B}_k,\mathcal{W}^{B}_k,\mathcal{G}_k,\mathcal{H}_k).
\]

- `P^B`: candidate contact point/region on B (B-local coordinates).
- `V^B`: desired target displacement/twist directions (B-local coordinates).
- `W^B`: **feasible/required contact wrench set or direction constraints**, not a single invented force trajectory.
- `G`: geometric constraints (gap width, corridors, swept-volume clearance, contact normals, required hook capture).
- `H`: event phases and stopping predicates.

For force applied at contact point `p` on B (origin `o_B`), the induced object wrench is:

\[
 w_B = \begin{bmatrix} f \\ (p-o_B)\times f \end{bmatrix}.
\]

This is a feasibility relationship, not full object dynamics. It must be coupled with friction cones, supports, gravity, joint/guide constraints, contact mode, and actuator capabilities. For quasi-static benchmark stages, evaluate candidate wrenches against contact equilibrium or feasible motion directions. For strongly dynamic actions, extend only after initial success.

**A 'rough force profile' should initially mean a *phase-wise constraint schedule*.** Example for pulling:

```text
Phase 0: reach with no contact
Phase 1: engage lip without exceeding lateral force bound
Phase 2: sustain axial pull; restrict transverse force/torque
Phase 3: release after measured displacement >= threshold
```

The agent can hypothesize these phases. Magnitudes are supplied from benchmark physics ranges, contact feasibility calculations or short simulator tests, with uncertainty tracked explicitly. Do not train or evaluate against fictitious force labels.

### 4.3 Example typed agent output (`SlotExtractAlign`, stage 1)

```json
{
  "stage_id": "extract",
  "goal_B": {
    "type": "relative_displacement",
    "frame": "object_B",
    "axis_B": [1, 0, 0],
    "min_distance_m": 0.12
  },
  "contact_B": {
    "regions": ["back_lip_or_inner_recess"],
    "normal_B": {"mean": [-1, 0, 0], "cone_half_angle_deg": 20},
    "engagement": "capture_feature_for_tensile_contact"
  },
  "motion": {
    "preferred_twist_B": [0.12, 0, 0, 0, 0, 0],
    "phases": ["approach", "engage", "pull", "release"]
  },
  "wrench_requirement": {
    "force_direction_B": [1, 0, 0],
    "required_magnitude_N": null,
    "magnitude_source": "must_be_calibrated_or_estimated_from_sim",
    "suppress_lateral_force": true
  },
  "geometry_constraints": {
    "max_tool_thickness_m": 0.012,
    "contact_feature": "lip_capture",
    "collision_free_entry": true
  },
  "completion": {"B_channel_coordinate_min_m": 0.12},
  "uncertainties": ["lip_contact_normal", "breakaway_friction"]
}
```

Values are **illustrative task specifications** and should be generated or populated from actual seeded scene geometry, not treated as universal constants. For initial tests, stage specs can be manually authored/validated before integrating any language agent.

### 4.4 Joint tool + functional patch + grasp grounding

Given stage `k`, tool candidate `A_i`, functional surface patch `u`, grasp `g`, robot/tool pose trajectory `\xi` and potential environment contacts `e`:

\[
 (i^*,u^*,g^*,\xi^*,e^*)
 = \arg\max_{i,u,g,\xi,e}
 P\big(\text{stage }k\text{ succeeds}\mid
 \mathcal R_k,A_i,u,g,\xi,e\big)
 \]

subject to **hard** geometry, IK, gripper aperture, tool stability, collision, force and contact-mode feasibility constraints. In v0 use lexicographic or constrained selection: **feasibility > success probability/robustness > end-state precision**. Do not include tool-switch cost.

Key grasp condition: a grasp must **leave the functional surface exposed**, preserve approach/clearance, and support reaction wrench without slip. A geometrically stable top grasp is not necessarily task useful.

Minimum candidate pipeline:

1. Load mesh, calculate local candidate patches using surface sampling, normals, curvature and thickness.
2. Retrieve candidate patches meeting stage geometry (hook capture, entry clearance, broad face, tangential contact).
3. Generate feasible grasps on each tool (existing sampler + collision/IK checks).
4. Reject grasps that occlude functional patch or cannot reach stage target while maintaining tool–B contact.
5. Screen candidate wrench against simple contact/friction and grip stability constraints.
6. Execute top candidates in simulation; rank by measured success, accuracy and robust feasibility.
7. Learn a scoring/ranking model **only after oracle/geometry-grounded baselines succeed**.

**Important novelty check:** An agent merely calling `choose_hook()` and `choose_flat_pusher()` is an engineering demonstration, not sufficient research innovation. The selection method must operate on geometry and measured physics, including tools with unseen shape/category labels.

### 4.5 Stage sequencing and closed-loop verification

Planning should happen at the *stage-level*, with measurable transitions:

```python
stage_specs = stage_agent.decompose(goal, scene_state)  # validated structured output
for stage in stage_specs:
    candidates = propose_joint_tool_patch_grasp(stage, tool_inventory, scene_state)
    for candidate in rank_by_grounded_feasibility(candidates):
        outcome = execute_contact_plan(candidate, stage, scene_state)
        if verify_stage_from_target_state(stage, outcome):
            scene_state = observe_state()
            break
    else:
        return {"success": False, "failed_stage": stage.id}
return verify_full_goal(scene_state)
```

Only allow retries within a predefined budget. Replanning after stage changes is encouraged. Stages are **semantic proposals**; the simulator's actual state is authoritative. Do not program the environment to award success because the agent chose the expected tool.

### 4.6 Where learning or RL enters

- **First:** Geometry/physics-grounded enumeration + grasp/pose planning + simulator execution. Get strong evidence that the interface is useful.
- **Then:** Learn a *stage-conditioned affordance scorer* over object/tool patch/grasp triples from simulator outcomes. This is likely the main learning contribution.
- **Optionally:** Replace the local handcrafted contact execution with a shared goal-conditioned policy trained with privileged ManiSkill state and phase-wise contact goals.
- **Last:** Distill to RGB-D/proprioception via imitation/DAgger, or use successful robot rollouts to train ACT/DP. This is a deployment extension, not the first-method milestone.

### 4.7 Role of the reasoning agent

**Reasoning should support decomposition and physics hypotheses, never bypass physical validation.**

Proposed decomposition mechanism:

- Input overall goal, scene/B geometry, fixtures, and measured state.
- Output 2–3 testable stages in a typed schema (`StageSpec`).
- Use a deterministic validator for reference frames, normalized directions, stage goal consistency, required geometric fields and available scene entities.
- Compare with a human/oracle stage-spec baseline to isolate language reasoning error from tool-grounding error.
- If the LLM API is absent, use cached stage specifications in the repo; benchmark and physics code must run offline.

Agent models and prompting are **pluggable**; avoid model lock-in or reliance on proprietary output that cannot be reproduced.

---

## 5. Immediate research hypotheses and experiments

### H1 — Geometry-first tool matching

**Claim to test:** Given the same semantic stage description, physical requirements and local surface geometry identify suitable **unseen tool objects** better than tool name/category alone.

- Compare semantic/name matching, geometric patch retrieval, force/geometry feasibility ranking, learned stage-conditioned ranking.
- Hold out object meshes and tool appearances; include shape-function counterexamples.

### H2 — Grasp is part of the affordance

**Claim to test:** Tool choice and grasp should be optimized jointly because the grasp may block functional contact or fail to transmit required wrench.

- Compare joint `(tool, patch, grasp)` search with `tool -> generic grasp`, `tool -> grasp-stability-only` and oracle task-grasp selection.
- Report percentage of geometrically suitable tools made unusable by a poor grasp, and improvement under joint reasoning.

### H3 — Sequential compositional generalization

**Claim to test:** Stage-specific requirements enable combining different tools for a target task, including previously unseen geometry and stage pairings, without retraining a separate policy for every tool sequence.

- Compare one-tool-only, fixed stage-tool mapping, end-to-end prompt -> tool-name LLM, per-stage physical matching, and oracle selection.
- Evaluate stage completion and full-task completion separately.
- Test cases where one tool can complete both stages to ensure the agent does not switch by habit.

**Potential flagship ablation:** Remove stage-specific force/motion/geometry requirements, leaving only semantic subtask text. If performance barely changes, the proposed representation is not yet justified.

### H4 (optional) — Agent decompositions help under changed geometry

Compare validated agent-generated decompositions against oracle stage specs and flat direct-to-tool inference. This should be an **evaluation**, not the central innovation, unless decomposition quality demonstrably dominates performance.

---

## 6. Baselines and metrics

### Baselines

1. **Oracle task stages + oracle tool/contact/grasp:** simulation upper bound using exhaustive/budgeted rollouts.
2. **Oracle stages + geometry-only tool/patch ranking:** tests physical reasoning gains beyond shape match.
3. **Oracle stages + independent stable grasp:** tests task-aware grasping.
4. **Agent stages + semantic tool-name selection:** LLM/planner baseline without tool-geometry grounding.
5. **Agent stages + physical contact matcher (proposed method).**
6. **Single best tool for entire task:** distinguishes sequential tool-use value from generic tool choice.
7. **Direct robot gripper / no tool:** determines when object-as-effector is necessary.
8. **Random / CEM or physics-only search under a matched execution budget:** checks whether learned affordance scoring improves search efficiency.

Do not make the proposed system compete only against strawman fixed heuristics; include a reasonably strong geometric tool- and grasp-search baseline.

### Metrics

**Primary**
- Per-stage and **full-task** success rate.
- Target-B pose/orientation error and constraint satisfaction.
- Held-out tool shape / family generalization.
- Selection correctness *relative to tested feasible tool–patch–grasp options*, not relative to a hand-assigned tool label.

**Physical validity**
- Contact force direction and normal deviation (using simulator as **measurement**, not pretending it was a video estimate).
- Contact slip, tool drop, target collision, fixture collision, undesired target motion.
- Wrench-feasibility rejection agreement with executed outcomes.
- Grasp-functional-surface accessibility and force-transmission success.

**Diagnostics**
- Tool candidate recall@K, feasible grasp recall@K.
- Number of actual simulation candidate executions per solved stage; planning runtime.
- Tool use distribution across geometry/physics conditions and task stages.
- Stage-decomposition validity and the fraction repaired by deterministic validation.

**Out-of-scope primary metrics in v0:** tool retrieval/switching time and action-economy savings. They may be recorded as descriptive numbers but **not** used for stage selection.

### Statistical protocol

- Split by scene seed and held-out tool/target geometry family; account for correlated rollouts from the same scene.
- Use paired task seeds for method comparisons, report confidence intervals and per-stage failure breakdown.
- Keep physics ground truth available for diagnosis, but separate privileged/oracle and deployable observation conditions.
- Distinguish failures of decomposition, object selection, grasp, motion planning and physical contact execution.

---

## 7. Implementation stages: restart in a branch, benchmark first

> The stages below are ordered by **risk reduction**, not by the final software dependency diagram. At every stage, deliver runnable tests/videos before building the next layer.

### Stage 0 — Clean branch and minimal ManiSkill harness

**Goal:** Establish an isolated research sandbox inside the old repository.

**Actions**

1. From the existing repository, create a research branch locally (see §8); do not modify the old Stage-4 experiments.
2. Pin Python, ManiSkill/SAPIEN/PhysX and PyTorch versions in an environment lock or requirements file; record system/GPU information.
3. Add a new package namespace, e.g. `src/opman_effector/`. Depend on ManiSkill directly; copy or import only uncontroversial reusable helpers (logging, videos, seeds, small geometry helpers).
4. Bring up one Panda or available xArm model with a simple gripper (confirm exact installed robot IDs); use privileged `state` observations first.
5. Build procedural rigid tool and target actor loaders; add seedable resets, force-contact telemetry, video recording and regression tests.

**Acceptance:** `gym.make` or equivalent loads an environment, resets reproducibly, records a tool contacting B, verifies measured displacement/force and writes a replay video.

**Do not yet:** call an agent API; build learned models; import old cost tables or old strategy registry.

### Stage 1 — Three-task benchmark mechanics **(first major research deliverable)**

**Implement in this order**

1. `SlotExtractAlign-v0` full dynamics, stage predicates and target-B frames.
2. `EdgeLiftAndSeat-v0` wedge/lift contact, environmental pivot and seating.
3. `RecessedDialAndSlide-v0` keyed recess/guide, rotation and physical translation.

For each task build:
- Seedable randomized scene with a target B, fixtures, candidate tools and goal.
- Privileged target pose/velocity/contact observations and camera views.
- Stage goals (`stage_1_success`, `stage_2_success`) plus full task success; independent verifier.
- Real contact sensing via ManiSkill pairwise forces where useful.
- Manually defined **oracle candidate tool/grasp/contact configurations** used only to show feasibility.
- 10–20 successful/failed test rollouts across parameter variations and saved videos.

**Acceptance:** Each task has physically valid successful oracle executions and at least one condition where different tool surface/grasp geometries lead to observably different stage feasibility. Produce a one-page benchmark report with seed-level outcomes and common failure modes.

**Risk gate:** If the two-stage task only works because of perfectly scripted pose teleportation or zero-friction assumptions, fix the environment before moving on.

### Stage 2 — Candidate everyday-object pool and affordance geometry

**Goal:** Replace hand-coded object choices with a manifest-backed pool.

**Actions**

1. Import YCB objects supported directly by ManiSkill; filter candidates with stable grasps and useful rigid contact surfaces.
2. Add curated rigid meshes for missing contact geometries (thin hook, wedge, broad flat face, slender rod); maintain independent held-out meshes.
3. Create mesh-processing cache for contact patches, normals, local thickness, hook-like concavities and graspable areas.
4. Add automatic candidate collision/reachability screening.
5. Generate stage-tool compatibility heatmaps with privileged simulation: tool × functional patch × grasp × stage.

**Acceptance:** Object identity can vary without changing benchmark code; the selection result changes sensibly with geometry. A repository manifest specifies source, mass, friction, collision assets, splits and license.

### Stage 3 — Typed object-B-centric stage requirement specification

**Goal:** Make the task intent independent of any particular tool.

**Actions**

1. Implement typed `StageSpec` with B frame, target transition, contact geometry, wrench/twist directions, temporal phases, environmental collision/clearance constraints, stage verifier and uncertainties.
2. Author **oracle stage specs** for all benchmark tasks; run deterministic constraint validators.
3. Implement an agent prompt that takes instruction + scene object/fixture descriptions and emits strict structured stage specs. For numeric geometry, use programmatic geometry computations rather than raw LLM guesses.
4. Validate/rewrite agent outputs to canonical scene units/frames; reject impossible references.
5. Build a JSONL cache for reproducible agent outputs and a test harness that does not require API access.

**Acceptance:** The agent can recover plausible stage decompositions on held-out scene configurations, while oracle specifications remain available as a controlled baseline. Invalid stage specs generate explicit diagnostics rather than random robot motion.

### Stage 4 — Joint tool–contact–grasp grounding **(core method MVP)**

**Goal:** Select executable tool configurations based on StageSpec, not names.

**Actions**

1. Propose candidate tool functional patches for each stage.
2. Compute object-centric target contact matches (normal alignment, tangential motion, hook capture, width/clearance, contact torque axis).
3. Sample or optimize tool grasps satisfying stability **and functional-surface exposure**.
4. Solve reachability/IK/collision for tool–target contact poses; screen approximate contact force/wrench capacity.
5. Rank feasible `tool × patch × grasp × contact pose` candidates; execute in sim and update stage state.
6. Implement direct gripper, generic stable grasp, semantic LLM tool selection, geometry-only and oracle baselines.

**Acceptance:** Full two-stage task executions on all three environments with **agent decomposition replaced by oracle stage specs** initially. Demonstrate held-out tool candidates can be selected by geometric/physical capability. Document cases where generic grasps block useful tool surfaces.

### Stage 5 — Learned affordance scoring + sequential generalization

**Goal:** Learn to rank candidates and generalize without expensive exhaustive trials.

**Actions**

1. Collect simulator outcomes for the same scene/stage over multiple candidate tools, patches and grasps; group data by independent initial scenes.
2. Train a small geometry/physics-conditioned success and pose-effect predictor (start with MLP + engineered physical descriptors; investigate point-cloud features only when justified).
3. Use a budgeted candidate proposer and learned ranker; compare to physics-only, geometry-only, random/CEM and oracle.
4. Evaluate new tools, target geometries and stage combinations.
5. Audit calibration and OOD behavior; prefer conservative physics filters to unsupported neural confidence claims.

**Acceptance:** Clear improvement on held-out tool meshes and stage-tool-grasp selection over strong simple baselines; better candidate efficiency under matched rollout budget. If it does not outperform physics-only ranking, simplify the method or reconsider novelty.

### Stage 6 — RL execution and optional human-video prior

**Goal:** Replace brittle stage-specific motion scripts only if necessary.

**Actions**

1. Train **one** goal-conditioned local contact-execution policy on privileged simulation state, conditioned on tool geometry and `StageSpec` contact targets; curriculum sample from near-contact stable initializations.
2. Domain-randomize friction, density, grasp offset, target pose and contact clearance.
3. Use RL rewards based on **measured change to B**, valid contact engagement, stable tool grasp and physical constraint satisfaction; avoid rewarding a named primitive.
4. Optionally use a human RGB-D demonstration as a prior for target-B trajectory/keyframes, *not* as a fixed tool identity or hand trajectory.
5. If stable, collect demonstrations and consider ACT/DP or DAgger student training on image + proprioception inputs.

**Acceptance:** Learned execution can replace one or more motion-script components and retains performance on held-out scene physical parameters. Video prior must earn its place through an ablation; otherwise omit from the core paper.

### Stage 7 — Real-world validation and paper experiments

**Goal:** Demonstrate the stage-to-affordance principle, not a new universal control stack.

**Actions**

1. Implement camera-calibrated object/fixture frames and physically realistic tool grasp poses.
2. Select 2–3 tool families and 1–2 highest-value two-stage tasks for safe xArm real-world trials.
3. Check actual motor/gripper load, tool retention and force/contact safety; limit high-force prying until hardware-safe.
4. Measure simulation-to-real gaps and use small parameter calibration or domain randomization as appropriate.
5. Complete H1–H3 baselines, paired statistics, visualizations and failure analysis.

**Acceptance:** Physically meaningful multi-stage object B manipulation on previously unseen physical tool instances, with reproducible videos and quantitative comparison to direct/semantic/geometry-only baselines.

---

## 8. Suggested branch layout, setup and immediate tickets

### 8.1 Branch creation (user action; not yet executed)

```bash
# Run from the existing repository root, after checking for uncommitted changes:
git status
# Save or commit existing changes before switching branches.
git switch -c research/sequential-object-effectors
mkdir -p docs src/opman_effector/{envs,assets,scene,stages,affordances,grasps,execution,learning,eval} \
         scripts/effector configs/effector tests/effector
cp /path/to/RESEARCH_PLAN_SEQUENTIAL_EFFECTORS.md docs/RESEARCH_PLAN_SEQUENTIAL_EFFECTORS.md
# Commit once the new files are in place.
```

The copy command's source is a placeholder: replace it with the downloaded Markdown file's actual local path. If the old repository already has an organized `src/opman/` package, use `src/opman/effector/` instead of introducing a second top-level package. The actual repository tree should be inspected before refactoring. **No repository modification or branch creation has been performed by this document.**

### 8.2 Proposed folder organization

```text
docs/
  RESEARCH_PLAN_SEQUENTIAL_EFFECTORS.md
src/opman_effector/
  envs/
    slot_extract_align.py
    edge_lift_and_seat.py
    recessed_dial_and_slide.py
    metrics.py
  assets/
    manifest.py
    mesh_import.py
    surface_patches.py
    tool_pool.py
  scene/
    object_frames.py
    scene_description.py
  stages/
    schema.py
    validator.py
    agent.py
    oracle_specs.py
  affordances/
    physical_requirements.py
    candidate_generation.py
    feasibility.py
    ranking.py
  grasps/
    sampler.py
    task_grasp_filter.py
  execution/
    controller.py
    rollout.py
    verify.py
  learning/
    dataset.py
    scorer.py
  eval/
    benchmark.py
    baselines.py
scripts/effector/
  smoke_envs.py
  oracle_rollouts.py
  build_tool_manifest.py
  evaluate_tools.py
  run_agent.py
configs/effector/
  benchmark.yaml
  tools.yaml
  physics.yaml
tests/effector/
  test_task_registration.py
  test_stage_verifiers.py
  test_contact_effects.py
  test_mesh_scale.py
results/effector/  # .gitignored, seed-level manifests + logs + video pointers
```

### 8.3 Immediate issues in priority order

**P0: Benchmark first**

- [ ] Confirm existing ManiSkill installation/version and available robot/gripper ID.
- [ ] Implement registration and a `SlotExtractAlign-v0` scene with dynamic B, a real lip and correct channel collisions.
- [ ] Implement two independent stage success predicates and full goal predicate.
- [ ] Generate first privileged-state oracle sequence: engage/pull with a slender tool; then rotate/align with another candidate.
- [ ] Confirm other candidate tool geometries fail/succeed for physically interpretable reasons.
- [ ] Implement and smoke-test `EdgeLiftAndSeat-v0`.
- [ ] Implement and smoke-test `RecessedDialAndSlide-v0`.
- [ ] Save a benchmark report and oracle videos. **Do not start the agent until this passes.**

**P1: Geometry and inventory**

- [ ] Implement procedural/curated mesh manifest, patch descriptors and collision validation.
- [ ] Load selected YCB assets and report how many are physically usable as candidate effectors.
- [ ] Implement tool functional-patch and grasp exposure tests.

**P2: Agent and grounded selection**

- [ ] Define validated `StageSpec` schema and three oracle specifications.
- [ ] Connect a reasoning agent with offline cached outputs and structured validation.
- [ ] Jointly ground tool, contact patch and grasp; execute and verify each stage.

**P3: Research contribution**

- [ ] Train stage-conditioned affordance scorer from matched candidate rollouts.
- [ ] Run tool-name-vs-geometry-vs-force-vs-joint-grasp ablations.
- [ ] Confirm held-out objects and task variations, and prepare a simple sim-to-real demonstration.

### 8.4 Initial experiment artifacts

```text
results/effector/benchmark_v0/
  config_snapshot.yaml
  seed_manifest.jsonl
  assets_manifest.json
  oracle_candidates.jsonl
  stage_rollouts.jsonl
  contact_diagnostics.csv
  evaluation_summary.json
  videos/
  benchmark_report.md
```

Each rollout record should include `task_id`, seed, target/tool mesh IDs, stage and grasp ID, selected contact patch, geometry constraints, actual B pose/twist before and after, contact forces, simulation conditions, termination reason and video reference.

---

## 9. Simulators, APIs and engineering notes

- ManiSkill is built on SAPIEN and supports custom `BaseEnv` tasks, scene construction, registration and explicit success evaluators.
- ManiSkill documents loading **YCB** rigid objects via `actors.get_actor_builder(self.scene, id=f"ycb:{model_id}")` and additional assets through `ActorBuilder`. Confirm the installed version before copying API examples verbatim.
- `self.scene.get_pairwise_contact_forces(actor_or_link_a, actor_or_link_b)` and net contact forces can be used for contact diagnostics. On GPU, creating contact queries may cause synchronization overhead; predefine frequently used pairs when possible.
- Batched heterogeneous object support exists but is not mandatory for the first proof of concept. Start with simple, inspectable CPU/single-environment contact rollouts, then scale to GPU batches.
- Keep visual rendering meshes separate from physically validated collision representations.
- Use ground-truth state as input initially. Camera observation, segmentation and vision generalization are later study factors, not v0 prerequisites.
- Pin numerical settings and include collision/force stability tests. Particularly thin hooks, slots and wedging contacts may be solver-sensitive.

---

## 10. Related work and novelty risks

This is a working shortlist, **not** a claim of exhaustive novelty clearance.

1. **MimicFunc (CoRL 2025):** One-human-video tool manipulation transfer through functional keypoints and a function frame. Our proposed work should differ by selecting *distinct functional effectors and grasps for different stages*, rather than primarily transferring a demonstrated tool trajectory.  
   https://proceedings.mlr.press/v305/tang25a.html
2. **Human2Sim2Robot (CoRL 2025):** Object-centric reward from one human video and simulation RL crossing the embodiment gap. Thus video-to-RL itself is not the novelty.  
   https://proceedings.mlr.press/v305/lum25a.html
3. **Dynamic Robot Tool Use with Vision Language Models / iTUP (2025):** VLM tool/contact grounding, motion planning and physics-informed grasp selection. **Directly overlaps with stage-to-tool-and-grasp reasoning; must be carefully compared.**  
   https://arxiv.org/abs/2505.01399
4. **PLATO: Planning with LLMs and Affordances for Tool Manipulation (2026):** Specialized agents for language interpretation, tool affordances and executable tool tasks. An LLM decomposition pipeline alone is unlikely to be novel.  
   https://link.springer.com/article/10.1007/s10846-026-02392-y
5. **Robot tool use: A survey:** Classical tool selection, physical affordances and tool manufacturing; useful for locating older joint tool/grasp planning and tool-substitution precedents.  
   https://pmc.ncbi.nlm.nih.gov/articles/PMC9885045/
6. **ManiSkill official documentation:** Custom tasks, actor loading, heterogeneous YCB assets, contact force APIs.  
   https://maniskill.readthedocs.io/en/latest/user_guide/tutorials/custom_tasks/intro.html  
   https://maniskill.readthedocs.io/en/latest/user_guide/tutorials/custom_tasks/loading_objects.html  
   https://maniskill.readthedocs.io/en/latest/user_guide/tutorials/custom_tasks/advanced.html

**Novelty hazard:** “Agent decomposes into pull and push, chooses hook and pusher, then scripted control executes” is a compelling **demo**, but by itself is unlikely a publishable CoRL/RSS algorithm. The paper needs a genuine technical advance in **tool-independent stage requirements and joint tool/contact/grasp grounding**, possibly learned across held-out object geometries, with strong physical baselines.

**Possible sharpened claim after early experiments:**

> A stage-conditioned object-centric contact-effect representation predicts which unfamiliar grasped-object geometry can realize a required target motion and which grasp preserves that capability. The representation enables novel sequential compositions of tool–target interactions in constrained manipulation scenes.

This should be established through ablations, not asserted by design.

---

## 11. Decisions that remain open (do not block Stage 1)

1. **Robot embodiment:** Reuse an existing ManiSkill Panda or xArm model first; later align to real hardware as needed. The new benchmark should not be tied to a specific robot URDF.
2. **Agent interface:** Start with structured scene descriptions and offline cached model output, then add RGB-D scene reasoning. Model choice is implementation detail.
3. **Continuous contact-force control:** First use pose/velocity-level contact planning plus measured force constraints. Add force-conditioned RL/admittance control only if scripted execution cannot transfer.
4. **Additional everyday assets:** Confirm mesh licenses and actual useful tool families after procedural tests. Prioritize contact geometry diversity over count.
5. **Sequential planning depth:** Keep two-stage objectives in the main benchmark; allow a third stage only when it is naturally required by physical constraints.
6. **Human demonstration:** Optional as a source for target-object effects/rewards later. Not required to validate the method.
7. **Real-world evaluation:** After simulated contact profiles and grasp retention are reliable, select a subset for xArm trials.

## 12. One-paragraph project context for a coding agent

We are starting a fresh ManiSkill-based research branch inside an existing Opportunistic Manipulation repository. The research question is how an agent can solve multi-stage contact-rich manipulation of a target rigid object B by selecting ordinary graspable rigid objects as temporary end-effectors for each stage. The agent decomposes a goal into semantic stages and emits **tool-independent, object-B-centric interaction requirements**: desired displacement/twist, contact region/normal, approximate force/wrench direction and temporal phases, target contact geometry, and environment/clearance constraints. A physically grounded module jointly chooses an available tool object A, its functional contact patch, a task-oriented grasp that exposes and supports that patch, and a feasible robot contact plan. After executing in ManiSkill, measured B state determines whether the stage is complete. **Do not optimize tool switching costs yet.** The immediate implementation priority is a reproducible three-task benchmark: (1) pull a target from a slit, then rotate and align; (2) edge-lift a plate and pivot/seat it; (3) rotate a keyed recessed target, then translate it into a guide. Begin with oracle privileged-state contact executions and procedural/YCB assets, validate genuine physics and stage/tool complementarity, and only then implement agent decomposition, joint tool–grasp grounding, learned affordance scoring, RL and sim-to-real. Treat old Stage 1–4 code as inspiration, not as a hard dependency.
