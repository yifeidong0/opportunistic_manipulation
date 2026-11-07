# Phase 3.1 — Physically grasped tools for play, world models, and MPC

Written: 2026-11-07. Updated: 2026-11-08 to require the physical-grasp versus frozen-tool ablation, ID/OOD success-rate comparison, and both rollout mosaics. Status: execution plan; no Phase 3.1 experiments have been run by the author of this plan.

## Claude: objective and execution contract

Execute this plan within **12 hours of wall-clock time from your execution start**, including implementation, grasp synthesis, play collection, model training, evaluation, videos, and handoff. Record `t0` and `deadline` immediately. This document is the authoritative Phase 3.1 plan. Read repository `CLAUDE.md`, inspect the current code and jobs, and preserve existing work. The planning session that created this file does not count toward the execution budget.

Replace the current frozen tool–end-effector relationship with a **separate dynamic tool retained by physical gripper contact**. Given a tool category and its instance geometry, synthesize several stable grasps that expose useful working surfaces. Use only the training grasp families for play and world-model training; reserve other families of the **same tools** for untouched grasp-pose generalization tests with MPC. Demonstrate how grasp placement changes useful interaction, retention, and manipulation performance.

Deliver a working, auditable module, not a new grasp-learning research project. Use conventional geometric grasp proposals, physical validation, explicit category/part priors, and existing manipulation infrastructure. The research question is whether the play → learned dynamics → MPC pipeline still works when the tool can slip, rotate within the hand, or fall out.

Required final evidence:

1. Dynamic-tool physics with genuine closing, holding, slipping, and release; no tool–TCP weld, hidden attachment drive, or pose-following implementation in the physical condition. An explicitly labeled frozen-tool condition is required as the ablation.
2. A grasp bank with stability, working-part access, diversity measurements, and frozen train/development/test partitions.
3. Physical-grasp play data, a trained world model, and closed-loop MPC evaluation on seen and held-out grasp families.
4. A matched video of **one tool interacting with one object under several different grasps/affordances**, including close views of the fingers and working part.
5. **Two final 3×3 mosaics, each at least 20 minutes of encoded playback**: physical grasp and tool frozen in the chosen grasp pose, using matched trial identities, with full-resolution individual panels and selection manifests.
6. Results, failures, reproducibility metadata, and a restart command. Negative results are acceptable; simulated rigid attachment presented as physical retention is not.
7. A mandatory **physical versus frozen × ID versus OOD success-rate table**, with counts, uncertainty, paired differences, and acquisition failures reported separately. The frozen-tool condition is a full primary comparison, not an optional historical diagnostic.

The category prior requested by the user is explicitly allowed here. Describe this module as **category-conditioned grasp synthesis**, and keep it separate from geometry-conditioned WM/MPC. Do not claim category-free grasp synthesis or novel grasping algorithms.

## 1. Current implementation: facts that determine the work

Inspected on branch `nov_5_contact_graph_2_13`. Recheck at execution start. Existing untracked assets/results belong to the user.

| Location | Observed behavior | Phase 3.1 implication |
|---|---|---|
| `src/opportunistic_play/envs/effectors.py` | `effector_agent_uid()` generates a `tool_fix` fixed joint below `tcp`; `tool_meshes()` bakes the mount into meshes and takes a convex hull. | Load the bare robot and a separate dynamic actor, with meshes in the tool body frame. Preserve the old path as a named rigid baseline. |
| `envs/effector_library.py` | `deep`, `mid`, `flip`, `side`, `roll45`, `roll90` are geometric mount variants, not physically tested grasps. | Use these only as proposal seeds; acceptance requires physical acquisition and load tests. |
| `envs/cube_scene.py` | CPU PhysX, 500 Hz physics / 10 Hz control; reset initializes a prescribed jaw aperture. `measure()` gathers contacts involving the target object. | Add tool pose/twist and finger–tool contacts, and an explicit acquisition state machine. |
| `src/bdex/contact_redistribution/robot.py` and `src/bdex/robots/xarm7_gripper.py` | An existing articulated gripper uses mimic PD control, a 4 N·m knuckle limit, and physical linkage loop-closure drives. Finger material friction is 2.0; the subclass uses a 15 mm torsional patch radius. | Reuse the mechanical gripper, audit calibration and sensitivity. The linkage drives are legitimate; a new drive from tool to TCP is forbidden. |
| `play/play29.py` | Branching restores simulator state; the pre-contact shortcut can call `robot.set_qpos(q_pre)` and skip navigation. | Disable this shortcut for physical tools. Moving the arm alone breaks the grasp; moving arm and tool together would hide the physical transport requirement. |
| `play/collector.py`, `planning/eval28.py`, `planning/evaluation.py`, `planning/skill_mpc.py` | Several paths replace jaw action with `0.0` when the effector has a fixed aperture. | Audit all callers. Zero is not necessarily “hold current aperture” for an absolute normalized jaw controller. Use an explicit closing/holding drive target. |
| `models/wm28.py` | Tool/finger geometry is cached in TCP coordinates; predicted state includes object dynamics and a TCP residual, but no independent tool motion. | Add tool state and transform tool geometry from its actual/predicted body pose at every step. |
| `graph214/archive.py` and downstream play/planning caches | Archived states and geometry signatures were designed for fixed effectors. | Include tool dynamics and grasp identity/state in snapshots and cache keys; disable incompatible caches until verified. |
| `scripts/v215b/mosaic215b.py`, `video215b.py`, `scripts/v2/clips29.py` | Existing selection, synchronized rendering, and WM-versus-simulator videos. | Reuse presentation code, but adapt state replay and split labels. A fixed-tool re-simulation cannot render a physical-grasp rollout faithfully. |

Phase 2.15b documents two relevant limitations: convex-hull tools prevented the intended scooping behavior, and some flat-object face changes lacked executable candidate coverage. Neither is automatically solved by physical grasping. Do not make successful scooping or broad flat-object reorientation a prerequisite for this 12-hour phase. Sources: `docs/cross_effector_wm_2_15b/RESULTS_215B.md` and `HANDOFF_215B.md`. Some historical handoffs contain stale “not done” lists; verify artifacts and logs rather than treating every sentence as current status.

## 2. Research basis and chosen method

These are design references, not claims that their reported performance transfers to this robot.

| Primary source | Useful finding or capability | Decision for Phase 3.1 |
|---|---|---|
| [Mahler et al., Dex-Net 2.0, RSS 2017; project](https://berkeleyautomation.github.io/dex-net/) and [grasp-sampling/quality API](https://berkeleyautomation.github.io/dex-net/api/grasping.html) | Parallel-jaw grasp sampling, frictional quality measures, and robustness under uncertainty are established tools. | Implement lightweight antipodal sampling with existing mesh utilities. Use analytical checks to reject poor candidates, then validate with this actual gripper in simulation. No Dex-Net training or dataset download is required. |
| [Fang et al., Learning Task-Oriented Grasping for Tool Manipulation from Simulated Self-Supervision, RSS 2018](https://arxiv.org/abs/1806.09266) | Grasp robustness alone does not establish utility for subsequent tool manipulation; the paper jointly considers grasping and task execution. | Measure exposed working regions and actual tool–object interaction in addition to lift/hold success. Reuse this principle, not its full learning pipeline. |
| [Chen et al., Task-Oriented Dexterous Grasp Synthesis Using Differentiable Grasp Wrench Boundary Estimator, IROS 2024](https://pku-epic.github.io/TaskDexGrasp/) | Relates task wrench requirements to the wrenches a grasp can support. | Test loads at the intended working part, including their moment arm about the grasp. Do not port the dexterous optimizer. |
| [SAPIEN 3: joint PD drives](https://sapien-sim.github.io/docs/user_guide/robotics/pid.html) | Drive targets apply finite forces/torques; force and acceleration drive modes differ. | Retain the tool with bounded finger actuation. Log drive mode, effort cap, stiffness, damping, and realized finger motion. |
| [SAPIEN 3: contacts](https://sapien-sim.github.io/docs/user_guide/getting_started/contact.html) | Contact records expose collision/contact information and impulses. | Validate finger–tool retention and distinguish it from tool–object and fixture–object interaction. |
| [ManiSkill actor builder, official source](https://github.com/mani-skill/ManiSkill/blob/main/mani_skill/utils/building/actor_builder.py) | Supports dynamic actors and multiple convex collision pieces, including CoACD processing. | Check the installed version, cache decomposition once, and assert collision pieces actually loaded. Do not silently accept failed collision cooking. |
| [Sundermeyer et al., Contact-GraspNet, ICRA 2021; official implementation](https://github.com/NVlabs/contact_graspnet) | Predicts 6-DoF proposals from point clouds; the released setup lists an older TensorFlow/CUDA stack. | Optional only if already working locally. Its integration cost and task-agnostic proposals make it unnecessary for this mesh-known, 12-hour experiment. |

**Chosen pipeline:** category/part prior → diverse antipodal proposals → approach and finger-collision screening → physical close/lift/load validation → preserve exposed working regions → diversity selection → group-disjoint splits → goal-free play on training grasps → dynamic-tool WM → MPC on seen and unseen grasp families.

This phase assumes known instance meshes and simulator state observations. It is not a test of visual category recognition, partial-point-cloud grasping, or real-world pose estimation. Make those assumptions visible in the report.

## 3. Scope, hypotheses, and success criteria

### Default scope

- **Three tool categories, one instance each**, selected from existing assets after a geometry/physics audit: start with a rod-like tool (large marker or screwdriver), a spoon/fork-like tool, and a wrench-like tool. Prefer spoon for the same-tool affordance video if physical pinching is feasible. Names select assets and priors, never special-case MPC actions or success.
- **Three target objects**, chosen before evaluation: a cuboid and two existing non-cubic rigid objects with differing support geometry. They are seen during physical play; this isolates grasp-pose generalization.
- Two fixture settings: no fixture and one existing step/wall configuration.
- Existing reorientation, reposition, and repose task definitions from the benchmark. Preserve their tolerances and dwell rules. Report each family separately.
- A compact new Phase 3.1 benchmark, not an unbudgeted rerun of the entire 1,080-trial historical benchmark.

Target **12 accepted pose clusters/tool**, with roughly 6 train / 3 development / 3 test, keeping related families intact. Minimum usable scope is **two tools and six clusters/tool**, approximately 3 train / 1 development / 2 test. These are targets, not permission to relax physics or fabricate diversity. Select final asset coverage using grasp feasibility and development probes, before looking at manipulation test outcomes; record every excluded category and reason.

### Falsifiable questions

| Question | Decisive measurement | Planning target, not a promised result |
|---|---|---|
| Can the grasp survive interaction? | Acquisition, transport, perturbed load, slip, and drop rates for independently repeated trials. | At least 9/10 screening repeats per retained grasp; ≥90% no-drop retention over nominal full-controller episodes as an engineering target. |
| Are grasps meaningfully diverse? | Distinct pose families, contact locations, tool-axis angle, exposed reach and working-part coverage. | ≥6 accepted clusters/tool; ≥3 meaningful depth/orientation/working-part families where geometry permits. |
| Does affordance filtering help? | Matched stability-only versus stability+working-part selections, using common probes and fresh seeds. | Improve interaction accessibility/progress without a material retention loss; report the tradeoff even if no gain. |
| Does MPC generalize to unseen grasps? | Same-tool seen versus held-out-family task success and retention, paired by target/fixture/goal/seed. | Useful task progress on both; ≤15 percentage-point success gap is an aspirational target, with uncertainty reported. |
| How much does freezing the chosen grasp simplify manipulation? | Physical-grasp versus frozen-tool SR in ID and OOD, on matched post-acquisition starts with the same controller. | Quantify the effect and its uncertainty; no presumed direction or required advantage. |
| Is the WM useful under physical grasping? | Dynamic-tool WM versus random candidate ranking and frozen-relative-transform prediction, on the same candidates. | Lower held-out tool-pose error/ranking regret and evidence of closed-loop benefit. No claim of benefit if results do not establish it. |

Report “module works” separately from “WM improves control.” A physically correct grasp bank and honest negative MPC result remain valuable. All intervals from the small grasp screen are descriptive; 9/10 is a screening rule, not proof of a population reliability bound.

## 4. Physical simulation implementation and integrity gate

### 4.1 Dynamic tool and real acquisition

Add an opt-in mode, e.g. `tool_attachment: physical`, preserving `rigid` for historical reproduction. The physical mode must:

1. Instantiate the bare xArm gripper and an independent dynamic rigid tool with gravity, finite mass/inertia, collision shapes, and unaltered simulated velocities.
2. Store visual/collision meshes in a canonical tool-body frame. Avoid applying the previous TCP mount twice. Fix conventions explicitly: `T_AB` maps coordinates in B into A; the current relative pose is `T_GT(t) = inverse(T_WG(t)) @ T_WT(t)`. Use the repository's wxyz simulator convention and explicit conversion to SciPy xyzw.
3. Reset the tool onto a table/support nest at a feasible pose; open, approach, close by PD target, lift away, and settle. The initial scene pose may be set at reset. **From closure onward, no pose/qpos writes or temporary tool attachment.** An optional supported pregrasp initializer can reduce approach work, but must still close dynamically and be reported separately from full table pickup.
4. Keep the closing/holding target active throughout transport and manipulation, bounded by the actual gripper effort limit. A constant target is acceptable; locking measured finger positions is not. Read back realized finger positions and gap.
5. Treat failure to acquire the requested grasp as a recorded failure. Allow at most two acquisition attempts in the default full-pipeline protocol; report first-attempt and eventual acquisition rates and charge both attempts. Do not retry until a favorable pose appears.

The supplied category pose is a desired proposal, not the achieved state. Record `T_GT_requested`, `T_GT_after_close`, and `T_GT_after_lift`. Diversity and split membership are checked on realized grasps too.

### 4.2 Geometry and parameter audit

- Use a single convex body for a nearly convex tool only when its grasp cross-section and working surface are represented adequately. Use a small cached convex decomposition for a spoon/wrench/other concave tool when its functional geometry matters. Default target: roughly 4–16 pieces, increased only if inspection shows a necessary feature is missing.
- Check mesh units, collision-vs-visual overlay, mesh thickness relative to contact offsets, COM, inertia, and duplicate/overlapping-piece effects. Decomposition must not inadvertently multiply the intended mass. Set/audit total mass and inertia explicitly.
- Existing library masses can be density-derived estimates; label them accordingly. Do not call them measured YCB masses. Keep target mass/friction fixed across comparisons.
- Preserve the real gripper linkage constraints. Verify that collision filtering leaves both finger–tool contacts enabled while avoiding invalid robot self-collisions.
- Current friction 2.0 and 15 mm torsional patch radius are repository settings, not newly verified measurements. Evaluate sensitivity to lower pad friction, lower drive effort, and smaller torsional patch radius. Do not assume joint torque converts to a constant per-finger force across openings.
- Start with existing 500 Hz / 10 Hz timing. On a small development set, compare increased solver iterations and/or halved physics timestep to identify numerical retention. Freeze settings before final grasp certification and data collection.
- Log materials for both contact partners and the effective friction-combine behavior. A high-friction pass alone is weak evidence. No arbitrary friction increase or inflated patch radius to rescue grasps.

### 4.3 Required tests before collecting physical play

1. **Open-and-drop:** after lifting over a safe area, command open. The tool must separate and fall under gravity. Save the video and pose/contact traces.
2. **No hidden attachment:** inspect the actor/joint graph; instrument forbidden tool pose writes after reset. A bounded lateral load must produce relative displacement or eventual loss when capacity is exceeded.
3. **Two-finger retention:** both pads establish sustained contact after closure; the tool is not held by table support, palm interpenetration, or a collision artifact.
4. **Transport:** actual arm motion to at least three orientations and a short lateral/vertical path while the tool remains independent. Disable `q_pre` teleportation in play, evaluation, oracle branches, and video replay.
5. **State restore:** snapshot includes tool pose/twist, arm and finger qpos/qvel, drive targets, controller state, and relevant counters/RNG. Restoring then executing an identical short action sequence reproduces outcomes within a declared tolerance. Check whether contact-solver warm-start differences prevent exact replay.
6. **Contact accounting:** separate finger–tool, tool–target, robot/finger–target, target–fixture, tool–fixture, and tool–table contacts. Direct finger pushing is not evidence of tool utility.
7. **Force timing:** accumulate impulses over all substeps for mean force `sum(J_substep)/control_dt`, and separately record peak substep force. Existing last-substep impulse × 500 is an instantaneous estimate, not a control-interval average. Use consistent units for load screens, reflexes, plots, and video.
8. **Geometry and model parity:** training and live planning use identical transforms; moving the tool relative to the wrist changes tool points but does not move finger points. A small physical interaction logs correctly into the new training schema.

At hour 2, require at least one valid close → lift → interact → open sequence. If absent, stop scale-up, reduce to a simple rod-like tool, and debug the physics. Never use a weld as the fallback.

## 5. Grasp synthesis: stability first, useful contact geometry second

### 5.1 Category priors and working parts

Represent category priors as small versioned configuration entries: preferred grasp region, candidate working regions, intended contact directions, and forbidden/occluded parts. Mark a few parts on the known mesh once if needed; a category name alone does not locate a handle in an arbitrarily oriented mesh. Document manual part annotation as supervision. No neural affordance model is required.

Examples: grasp the spoon handle while exposing bowl/edge/back; grasp a screwdriver handle while exposing the tip or shaft; grasp a wrench shaft while exposing its head/side. Distinguish conventional use from opportunistic pushing. A marker need not write; its exposed tip/side can be tested for pushing. A reversed grasp can be useful if it leaves a different effective working part exposed, but must pass the same physics checks.

Candidate record fields:

```text
tool_asset, category, mesh_hash, collision_hash, part_prior_version
proposal_id, parent_family, requested_T_GT, jaw_opening, approach_direction
contact_points_tool, contact_normals_tool, preferred_working_patch
mass_inertia_config, controller_config, physics_config
realized_T_GT_samples, acquisition_results, retention_results
slip_mm_deg, tested_force_torque_envelope, exposed_patch_metrics
cluster_id, split, validation_seed_ids, rejection_reason
```

### 5.2 Proposal funnel

1. Sample approximately **1,000–3,000** geometric proposals/tool, cheaply. Mix area-weighted antipodal contact pairs, handle cross-section samples, depth samples, and rotations around the closing axis. Seed from existing mount variants without treating them as ground truth.
2. Require jaw-width feasibility with clearance, approximately opposing surface normals under a conservative friction assumption, collision-free palm/finger approach, feasible closing sweep, and arm reachability. Antipodality is only a necessary heuristic here: two ideal point contacts do not establish resistance to all 3D torques. Pad contact and torsional behavior require physical validation.
3. Stratify before expensive simulation so only the highest-scoring depth/orientation family does not consume the budget. Keep about **48** candidates/tool for initial physical screening.
4. Close/lift/transport each once. Keep up to **24** survivors/tool for load probes and perturbations; aim for **12** distinct final clusters. Save failed proposals with reasons and stage counts.
5. Define an admissible set by hard stability/accessibility checks; choose diverse members inside it. A weighted diversity score must never compensate for dropping the tool.

### 5.3 Loads that represent object interaction

Use two screens, both fixed before test evaluation:

- **Object-independent retention:** hold under gravity; translate and rotate at the intended controller speed/acceleration envelope; apply bounded forces at each candidate working patch and bounded torsional loads. Applying a force at a working point creates `tau = (p_work - p_grasp) × F`; a COM-only force misses the leverage that destabilizes tool use. External-force tests are diagnostic screens, clearly separated from ordinary manipulation rollouts.
- **Generic interaction probes:** actual pushes against a standardized block and a fixture, in several directions, followed by release/back-off and settling. Probe objects/configurations are separate from final evaluation goals. Check whether the tool working part contacts first, stays exposed, moves the object, and remains retained.

Starting development ladder: 1, 2, and 5 N applied at working patches; 0.05, 0.10, and 0.20 N·m direct torque probes where appropriate. These are initial engineering values, not certified requirements. Before certification, use training/development pilot contacts to define the operating load envelope, including target mass/friction, moment arm, gravity, and acceleration; freeze it. If nominal MPC regularly exceeds that envelope, count the failure and report it rather than retrospectively changing the screen.

For the retained shortlist, use 10 deterministic perturbation repeats combining small reset error (initially ±2 mm / ±3°), friction/effort variation, and measured or declared mass uncertainty (initially ±10%). Separate nominal performance from adverse-corner tests. Example sensitivity settings: pad coefficients 0.6/1.0/2.0, 50/75/100% of the existing effort limit, and several plausible patch radii no larger than the pad geometry; use a small stratified subset, not the full Cartesian product.

Provisional slip thresholds, frozen after development calibration:

- Reference pose is the realized pose **after acquisition settling**, not the requested pose.
- During free hold: ≤3 mm translation and ≤5° relative rotation.
- During a probe: ≤5 mm and ≤10° sustained relative change; also report peaks and distributions, so a threshold does not conceal creep.
- Exceeding the probe threshold for >0.2 s is a **repose/slip event**, even if the tool remains held. Loss of supporting contact plus separation/fall is a **drop**. Do not require table impact to recognize a drop.
- Keep a separate relaxed-retention label for diagnostic near-failure data. Do not mix it into the “stable grasp” bank.

Record maximum supported load with censoring: a grasp that passed the largest tested load has capacity **at least that load**, not a measured ultimate capacity. Stability is claimed only within the tested envelope.

### 5.4 Affordance/accessibility and diversity

For each stable grasp measure:

- Exposed working-patch fraction, distance from pads/palm, and reachable contact directions before the gripper collides with the target/table/fixture.
- Working reach/moment arm from the actual contact region; longer reach is useful but increases torque demand.
- Probe motion/rotation of the target, tool-first contact fraction, and frequency of unintended direct hand contact.
- Realized grasp contact coordinates, normalized depth, tool-axis angle, roll, and identity of the exposed working patch.

Choose by Pareto filtering or a simple declared lexicographic rule: physical retention → working-part access → diversity. Save a stability-only control with the same candidate count, simulation budget, perturbations, and diversity selection, omitting only the working-part filter/ranking. Fresh probe seeds assess utility without reusing the acceptance labels as evaluation.

Use symmetry-aware pose distance and contact-patch distance. Cluster near duplicates (initial scales: translation <max(5 mm, 0.05 tool length), rotation <10°, similar contact region). Report nearest-neighbor distances, cluster counts, depth/roll ranges, contact heat maps, and working-patch occupancy. Rotating a perfectly cylindrical tool about its symmetry axis is not new functional diversity; near-identical jittered grasps are not new families.

Produce an annotated grasp atlas: canonical tool view, both finger contact regions, exposed working patch, realized pose, stability/load summary, and split color. Verify the atlas against actual grasp videos.

## 6. Grasp splits and leakage controls

Freeze `GRASP_SPLIT_31.json` **before downstream play collection and WM training**. Group all descendants of one proposal family and all near-duplicate realized poses together. Assign whole families/clusters, not random transitions or nearby pose perturbations.

- **Train:** physical play, dynamics training, and optional training-only near-failure examples.
- **Development:** controller thresholds, checkpoint selection, training early stopping, and feasibility debugging.
- **Untouched grasp test:** held-out depth/orientation/working-part families of the same tool instances; no play trajectory, learned dynamics label, normalization statistic, graph archive, POM, V model, or MPC tuning from these families.

Aim for held-out poses at least **0.15 tool length in contact location or 20° in non-symmetric orientation** from training grasps. Check task-relevant patch identity too. Report actual nearest-training distances and whether test grasps are interpolation or extrapolation. If geometry cannot support that gap, say “held-out grasp configurations,” not a strong OOD claim. Preserve separation from development families as well.

Offline mechanical certification of test grasps is allowed under the **same pre-frozen, goal-independent protocol**: it defines the stable-grasp population. Its traces are excluded from all learned models and tuning. Do not select test grasps using final manipulation goals/success, or hide the selection protocol. Call the result generalization **conditional on independently certified stable grasps**, not unseen-tool generalization.

After acquisition, a requested test grasp that settles into a training cluster does not count as valid OOD. Log an acquisition/split mismatch and include it in requested-grasp end-to-end accounting. Quarantine it from the conditional OOD analysis. Similarly, quarantine cross-split pose drift in collected play; do not silently transfer samples between partitions.

Check provenance at the full rollout/branch-root level. All sibling branches and nearby windows from one saved state stay together. Static geometry may be shared across same-tool grasp splits; grasp outcome labels may not. Reusing a historical fixed-tool checkpoint is permitted only as a separately labeled baseline, not as evidence that it learned physical grasp dynamics.

## 7. Physical play, WM, and MPC integration

### 7.1 Play collection

Use existing goal-free contact/action families, adapted to current tool geometry, with approximately equal charged simulation budgets across training grasps. Include approaches, back-offs, quiet holds, failed contacts, slips, and drops. Do not retain only useful target motion. Report acquisition/transport ticks separately and also in total cost.

Start with **30,000 control transitions** for an end-to-end training smoke test; target **100,000–200,000** if measured throughput allows. Balance categories, grasp families, fixtures, contact/no-contact, and interaction directions. Limit redundant idle segments without deleting their contribution to charged interaction cost. Use training-only borderline grasps/load perturbations for a small auxiliary slip dataset if the stable bank provides too few failures; label and account for that distribution explicitly.

Archive jumps are permitted only as explicit new branch/reset starts with a complete tool+robot snapshot. Never concatenate across them as a physical trajectory. Disable graph replay/cached geometry that does not include grasp state; a drop ends the current interaction episode. Recovery is a new recorded acquisition, not a pose repair.

Store tool and target poses/twists, TCP pose/twist, finger qpos/qvel/gap, commanded holding target/effort cap, action, contact-pair summaries, timestamps, termination reason, and geometry/physics/split hashes. Keep slip and acquisition metadata available for analysis even when not used as model input.

### 7.2 Minimal useful world-model change

Reuse the existing geometry-conditioned backbone and rollout API. Add the smallest extension that represents the missing state:

```text
observed state = target pose/twist + TCP pose/twist + tool pose/twist
               + realized finger state + holding command + scene geometry
prediction    = next target state + next tool state/relative-pose increment
               + existing TCP residual + optional slip/retention probability
```

- Geometry tables store tool-body points separately from finger geometry. Transform the tool with `T_WT(t)` and fingers with robot kinematics. At future WM steps use the **predicted** tool state; never use future simulator measurements or keep actual future tool geometry cached.
- Add a small tool-motion/relative-transform residual head and associated loss, rather than redesigning the entire network. An explicit baseline predicts `T_GT(t+1)=T_GT(t)` inside each horizon; it still executes in the physical environment and receives the measured current pose on each replan.
- Prefer kinematic/geometric inputs; simulator contact forces can supervise events and support diagnostics/reflexes. If any simulator contact channels enter the policy/model, label the privileged observation and match it across comparisons.
- Train the new model from scratch on Phase 3.1 training grasps as the clean default. Time a small run first; use a compact existing ensemble configuration if necessary. Do not silently load old static-geometry weights into incompatible schemas.
- Compare dynamic-tool and frozen-relative-transform prediction on identical training data/update budgets. A single trained model with its tool-dynamics output clamped is a cheaper **inference ablation**, not a separately matched training ablation; label that distinction if used.
- Validate 1/5/10-step open-loop prediction of both target and relative tool pose, including no-motion cases, contact onset, sustained contact, and slip strata. Compare constant-state and constant-relative-pose predictions. Evaluate slip recall/calibration only if enough positives exist; report counts.

Checkpoint schema, feature normalization, geometry-table and split hashes must be stored with the model. Use development data only for model selection. Save a prediction-versus-simulator clip showing both the target and the tool relative to the fingers.

### 7.3 MPC adaptation

Keep the existing arm action representation and candidate families where valid. Update candidate working points, gripper clearance, and tool geometry from the current measured relative pose at every decision. Keep the grasp holding command explicit and fixed within an episode initially; learning regrasping is out of scope.

Rank candidates with learned target progress plus a declared retention/slip risk term. Normalize terms, tune their weights only on development data, and use the same action/force envelope across compared controllers. If the optional slip classifier has inadequate positives, use uncertainty and observed-slip termination; do not present an unvalidated probability as a reliability guarantee.

Audit historical POM, V pre-ranker, and graph-cache assumptions. Disable them initially if they assume a fixed mount. Retrain only if the measured benefit justifies the remaining budget, with physical training grasps only. Otherwise the main method is a plainly labeled WM-only MPC variant. Do not let a stale outcome model supply most decisions while calling the result a new physical WM controller.

No candidate simulation in the main learned ranker. A simulator rollout ranker is allowed on a small frozen-state diagnostic subset and must be labeled privileged. Replan from measured current state; stop safely on drop/excessive slip. Do not snap the tool back into place, silently regrasp, or finish the target task with the bare hand after a drop.

## 8. Evaluation with meaningful controls

### 8.1 Grasp-bank and affordance evaluation

Report the funnel per category: proposed → geometry feasible → acquired → lift/transport stable → load stable → accessible → distinct clusters. Include acquisition failures and categories with no usable grasps.

Compare stability-only and stability+affordance banks with matched cardinality, diversity procedure, and proposal/validation budgets. Use fresh seeds and common generic interaction probes. Report retention, slip, target displacement/rotation, tool-first contact, hand collision, and working-part access. This establishes whether the added affordance step is useful without claiming a new synthesis method.

### 8.2 Closed-loop matrix

Default main matrix:

```text
3 tools × (2 seen + 2 held-out grasps/tool)
        × 3 target objects × 2 fixture settings × 3 task families × 2 seeds
= 432 main-controller attempts
```

Run this matrix in **both physical-grasp and frozen-tool conditions**: 432 requested trials per condition, 864 total (288 per condition / 576 total for two tools). A seen-grasp evaluation rollout uses new starts/seeds, not a training trajectory. Freeze the exact selected grasp IDs, goals, starts, seeds, acquisition-attempt limit, and episode horizon before final evaluation. Use **60 s simulated manipulation time / 600 control ticks** as the initial cap, consistent with recent evaluation naming; change it only at the throughput gate before the manifest is frozen.

#### Mandatory attachment ablation: actually grasped versus frozen in the chosen pose

- **Physical grasp:** execute real approach, finger closure, lift, and settling. Continue with finite-force finger control and an independent dynamic tool. Slip, repose, and drop remain possible throughout manipulation.
- **Frozen tool in chosen grasp pose:** for each successfully acquired paired start, preserve the exact realized `T_GT_after_lift` and freeze that relative transform using a declared rigid attachment. Use the selected synthesized grasp, not the historical default mount. The target and tool–target/environment contacts remain physically simulated. The frozen condition eliminates relative tool–hand motion only; do not teleport the arm to interaction points.
- Match target/fixture state, goal, arm pose, initial finger geometry, tool collision geometry, mass/inertia, materials, control limits, horizon, candidate-generation code/random seed, and compute budget. Avoid double-counting tool mass or introducing constraint forces through initial penetration. Allow any necessary attachment initialization to settle and verify equivalent starts before timing manipulation.
- **Primary causal comparison:** use the same Phase 3.1 WM checkpoint, observation interface, MPC settings, and ranking code in both conditions. Only the execution attachment mode changes. Do not also replace the learned tool-dynamics prediction with a constant transform: that is a separate model ablation below. Candidate sets may diverge after the actual states diverge; keep the algorithm and random streams matched.
- If time permits, train a separate frozen-physics WM on matched training-grasp play and evaluate it in frozen physics as a secondary, explicitly labeled system comparison. Match data/update budgets. This changes both training and execution dynamics and cannot replace the primary attachment-only ablation. Never train on OOD grasp rollouts.
- **ID** means training grasp families evaluated on fresh starts/seeds; **OOD** means the same tool instances in untouched held-out grasp families. Use identical split membership in both attachment conditions. Neither means unseen tools or categories here.
- Main paired manipulation SR uses the common successfully acquired, valid post-lift start population. Attempt acquisition once per requested trial under the declared retry policy, save that state, then run both branches. Failed acquisition cannot supply a matched post-lift pair: report it in the full requested-trial denominator and physical end-to-end SR, never silently exclude it. An optional frozen-from-requested-pose trial can assess an idealized pipeline, but belongs in a separate table because it bypasses acquisition and may start at a different pose.
- Persist `pair_id`, `attachment_mode`, requested/realized grasp pose, acquisition outcome, split, checkpoint hash, and both outcomes. Report paired SR differences and confidence intervals independently for ID and OOD, plus their difference if sample size permits. Frozen retention is guaranteed by construction; report its slip/drop metric as structurally disabled, not evidence of superior physical grasp quality.

Required headline table (fill from raw records, never video selection):

| Execution condition; same WM + MPC | ID manipulation SR, successes/N (95% CI) | OOD grasp manipulation SR, successes/N (95% CI) | ID−OOD gap |
|---|---|---|---|
| Physical gripper–tool contact | pending | pending | pending |
| Tool frozen at the matched chosen pose | pending | pending | pending |
| Paired difference: physical − frozen | pending | pending | pending |

Also show per-task/per-tool breakdowns, physical acquisition SR, physical end-to-end SR over all requested trials, and counts of unmatched/invalid starts. Apply the same target success and dwell criterion to both conditions; additionally require retention in the physical condition. Show task-only SR as well to expose any difference caused by that retention requirement.

Prioritize controls on a preregistered balanced **108-attempt subset** (or 72 with two tools), one quarter of the main matrix, retaining both split conditions and all tool/target/task/fixture strata across seeds:

| Condition | Purpose |
|---|---|
| Physical grasp + dynamic-tool WM MPC | Main method. |
| Physical grasp + frozen-relative-transform prediction | Is tool-relative dynamics necessary beyond observing the current grasp? Use the same measured start and candidate generator. |
| Physical grasp + random feasible-candidate ranking | Does the learned ranking help? Same candidates, safety screens, and action budget. |
| Frozen tool at chosen pose + same dynamic-tool WM MPC | Required full-matrix attachment ablation above; not restricted to this auxiliary subset. Distinct from freezing only the predictor's relative transform. |

Also use approximately 24 development decision states × 16 frozen candidates for a diagnostic ranking audit. Execute branches in the physical simulator from complete identical snapshots. Compare WM, constant-relative prediction, random, and privileged oracle ranking. Charge these simulator ticks; keep them separate from the closed-loop test set.

For controller comparisons, replay a saved physically acquired initial state where reproducible to isolate ranking. Report this conditional benchmark separately from the **full acquisition-plus-manipulation** main attempts. If matched restore is unreliable, use paired requested grasp/reset seeds and report realized-pose differences rather than claiming identical starts.

### 8.3 Metrics and accounting

- Primary: task success with the existing position/orientation/dwell rule **and the tool still retained**. Also report task-only success, acquisition success, success conditional on acquisition, requested-grasp end-to-end success, slip/repose rate, and drop rate.
- Target final error, first-success time, held-success duration, peak/mean contact force, relative-tool translation/rotation drift, direct finger–target contact, timeout and IK failures.
- Counts/denominators for every stratum. Physical acquisition failures and drops are task failures, not invalid physics exclusions. NaNs, missing collision geometry, and corrupted logs are technical invalids; report and retain their counts separately.
- Paired differences for matched trials; bootstrap by shared context/grasp family rather than treating every transition as independent. With two or three tools, show per-tool results and avoid broad population claims.
- Inspect the seen-to-test gap together with mechanical difficulty. Report held-out grasp working reach and independently certified stability, so a harder torque distribution is visible rather than conflated with learning failure.
- Preserve the full frozen matrix regardless of how videos are selected. No final-test retuning. A post-test change gets a new version and a clearly labeled exploratory result.

## 9. Videos: required evidence and exact duration accounting

### 9.1 Same tool, same object, different grasp/affordance

Produce a short, readable comparison with **at least four accepted grasps of one tool**, preferably six. Choose grasp IDs by geometry/working-part coverage before final task outcomes. Include both seen and held-out grasps, mark the split, and do not edit away acquisition/retention failures.

Use one common target/start/goal/fixture and a common random seed. Show two experiments:

1. **Matched working-part probe:** request the same working-patch trajectory/contact direction. Solve the corresponding EE trajectory for each grasp from its actual tool transform. This isolates reach, collision clearance, and torque transmission; if unreachable, show that result.
2. **MPC interaction:** let the same controller adapt to each grasp with matched candidate/compute budget. Show resulting target motion, grasp drift, and failure modes.

Include close-up closure/lift footage; an inset of tool-relative pose and exposed working patch; grasp depth/angle, current and goal object state, simulated finger–tool and tool–object forces, slip, and outcome. Do not compare identical wrist commands and call them identical tool actions. Provide both clean and contact-annotated versions with synchronized timing, using existing visual conventions.

### 9.2 Two final 20-minute 3×3 mosaics: physical and frozen

Produce one mosaic for **Physical grasp — simulated gripper–tool contact** and one for **Frozen tool — rigid attachment at chosen pose**, using the same checkpoint/controller from the primary ablation. Each composite must be at least 20 minutes; do not sum duration across conditions or panels. These are sequences of logged episodes, not single uninterrupted 20-minute grasps. A continuous endurance episode is optional and must be labeled separately.

Use the same `pair_id` in the same panel/slot of both mosaics, with identical goals, split labels, view, playback speed, and start time. Display attachment condition persistently and show ID/OOD aggregate benchmark SR in the introduction/caption, with denominators; never compute SR from the curated montage. In frozen footage, label finger–tool retention forces/slip as constrained or N/A rather than presenting attachment constraint forces as physical grasp contact measurements.

Default layout preserves the repository's six-seen/three-held-out panel convention while emphasizing this phase:

| Row / column | Seen grasp group A | Seen grasp group B | Held-out grasp families |
|---|---|---|---|
| Reorientation | New evaluation rollouts | New evaluation rollouts | Same tool instances, unseen grasp poses |
| Reposition | New evaluation rollouts | New evaluation rollouts | Same tool instances, unseen grasp poses |
| Repose | New evaluation rollouts | New evaluation rollouts | Same tool instances, unseen grasp poses |

Cycle tools, target objects, fixture settings, and grasp IDs within each panel. Every displayed episode must have a unique source ID within its condition; matching a trial identity across the two actual execution conditions is required and is not duplicate footage. Select a common list of at least **20 distinct pairs/panel**, stratified across both-success, physical-only success, frozen-only success, and both-failure where available. This paired-selection rule takes precedence over independently curating 15 successes/5 failures per condition. Show actual outcome mixes, including discordant pairs; do not substitute easier frozen episodes or fabricate missing outcomes.

Duration is a planned resource, not an afterthought. For synchronized slot `k`, let `d_k` be the longest actual shown simulation duration among the **18 matched episodes across both mosaics**, capped only by the declared episode/video policy. Use this common slot duration for both exports. At the repository default playback speed 0.6×:

```text
encoded_seconds = sum_k(d_k / 0.6) + 0.4 × (number_of_slots - 1)
target: encoded_seconds >= 1,200
```

Examples: 20 slots averaging 36 s of actual simulation give about 20 min 08 s; 30 slots averaging 24 s give about 20 min 12 s. These are budget examples, not reasons to pad or truncate footage. Measure actual durations before final selection. Reserve additional logged rollouts when early success would make the montage too short. With a 60 s cap, never imply a first-20-second failure excerpt is the complete attempt; show the decisive failure or label truncation explicitly.

Synchronize slot starts and separators across both exports. Freeze an early terminal panel only until the longest real episode in that paired slot ends; label held frames and retain the original success/failure and simulation timestamp. Report active versus synchronization-hold duration per condition so the extra frozen time is visible. No looping, arbitrary freeze padding, fabricated slow-motion duration, or replaying the same episode. Use 0.4 s fully white separators and 0.6× playback consistently; state simulation time and playback speed separately.

At hour 3–4, benchmark rendering a paired slot in both attachment conditions with actual Phase 3.1 state logs. Estimate total frames, rendering wall time, encoding time, and disk size for **two mosaics / 18 individual panels**. Stream frames; never keep a full 20-minute mosaic in RAM. Render each segment atomically and resume from completed segment hashes. Begin final rendering as soon as paired evaluation rollouts become available.

Required outputs under `results/phase_3_1/videos/`, copied into `interesting_results/31/`:

- `physical_grasp_integrity.mp4`: close/lift/load/open/drop diagnostics.
- `same_tool_grasp_comparison_clean.mp4` and `_contacts.mp4`.
- `grasp_atlas.png` (or PDF) with split/working-part labels.
- `wm_tool_object_prediction.mp4`.
- `mosaic_physical_grasps_20min.mp4`, nine individual full-resolution panels, and a compact web copy if useful.
- `mosaic_frozen_grasps_20min.mp4`, nine individual full-resolution panels, and a compact web copy if useful.
- `mosaic_manifest.json`: shared pair/slot layout plus condition-specific source trial IDs, checkpoint, split/grasp IDs, timing, outcome, trim/freeze intervals, and provenance; distinguish curated visuals from benchmark rates.
- `attachment_ablation_sr.csv` and a readable SR plot/table: both conditions × ID/OOD, counts, intervals, paired differences, and acquisition accounting.

QA both files with `ffprobe` and sampled beginning/middle/end frames: each ≥1,200 s actual duration, matching slot durations and pair IDs, 3×3 layout, all nine panels populated, readable sidebar, synchronized time, no duplicate source IDs within a condition, correct attachment/split/goal/outcome, complete final frames, matching force units, no invisible physical tool actor. Use recorded transforms for rendering if deterministic action re-simulation fails; label render-only replay. Re-rendering recorded state for visualization is not manipulation execution and must never supply evaluation outcomes.

Provide links to all local videos and their originals in `interesting_results/31/README.md`. Local artifacts are mandatory; external website publication is not on this phase's critical path.

## 10. Twelve-hour schedule and explicit cut rules

The elapsed-time boxes below sum to 12 hours. Background collection/training/rendering may overlap only within the existing resource guard. Treat elapsed time, total CPU work, GPU work, and simulation time as different quantities.

| Elapsed | Work and deliverable | Gate / reduction rule |
|---|---|---|
| 00:00–00:30 | Inspect branch, active jobs, environments, assets, GPU/CPU/RAM/disk; create run ledger and manifest skeleton; choose provisional tools; measure a baseline rollout. | Verify installed APIs and guard limits. No new dependency project. |
| 00:30–02:00 | Dynamic actor, physical closure/holding, contact labels, no-teleport path, snapshot smoke; close → lift → interact → release video. | If gate fails, focus on one rod-like tool until physics is correct; do not launch large play. |
| 02:00–03:30 | Proposal synthesis and physical certification; part-access probes, diversity plots, freeze split; adapt logging and WM feature schema; implement matched frozen mode and benchmark paired rendering. | Prefer 3 tools; fall back to 2 based on mechanical feasibility and the two-condition/two-video throughput forecast. |
| 03:30–05:00 | Physical play collection; first 30k-transition smoke; finish dynamic-tool output head and leakage/feature checks. | Grow toward 100k–200k only if acquisition, contact, and throughput are healthy. |
| 05:00–06:30 | Train compact WM and run development prediction/MPC checks; freeze checkpoint/controller. Prepare final evaluation and mosaic job lists. | Cut additional architectures/POM/V training first. If extended head fails, retain the measured-state frozen-relative baseline and report the main model as incomplete, not silently equivalent. |
| 06:30–09:30 | Run both attachment modes on the matched main matrix; auxiliary controls as budget permits; same-tool comparison; start both mosaic renders as pairs complete. | Reduce auxiliary controls/oracle states first; protect both attachment conditions, ID/OOD and all task families. No test-driven tuning. |
| 09:30–11:15 | Complete both protected mosaic exports, ID/OOD SR comparison, model/probe plots and failure clips. | No new modeling work. If more footage is needed, collect genuine paired supplemental rollouts; keep them separate from primary SR. |
| 11:15–12:00 | Final QA, copies, results/limitations, run ledger, restart commands and handoff. | Report unmet criteria and exact missing artifacts. Never mark incomplete outputs complete. |

### Throughput admission calculation

Use pilot measurements rather than assuming historical fixed-tool rates survive physical acquisition. Estimate separately:

```text
evaluation_wall ≈ N_attempts × measured_seconds_per_attempt / effective_workers
render_wall ≈ remaining_frames / measured_aggregate_render_fps
training_wall ≈ steps × measured_seconds_per_step
```

Add at least 25% contingency for acquisition, contact instability, failed jobs, and I/O. Reserve approximately the final **2.5 hours for video/report work**, with rendering allowed to begin much earlier. The 20-minute mosaic with nine live views represents substantial scene-rendering work; reducing web resolution helps encoding but may not eliminate simulation/re-render cost.

The nominal two-attachment matrix plus two auxiliary controls is 432 × 2 + 108 + 108 = **1,080 execution trials**, plus acquisition/screening work. At an illustrative 127 s/execution and 12 effective workers this is about 3.2 h before contingency; **127 s is only a historical fixed-tool reference**, not a Phase 3.1 measurement. Therefore admit this full scope only if the measured forecast fits. The two-tool fallback is 288 × 2 + 72 + 72 = **720 execution trials** (about 2.1 h at that illustrative rate). Drop or shrink the auxiliary controls before dropping an attachment condition. Account separately for shared physical acquisition and both rendering pipelines; protect ≥20 minutes per export. If further reduction is necessary, reduce paired benchmark seeds/contexts symmetrically before freezing the manifest, while reserving enough distinct paired episodes for all nine video strata.

Preserve this priority order when reducing scope:

1. Physical validity and release/slip tests.
2. At least two feasible tools, real grasp diversity, untouched held-out families.
3. Train-play → WM → MPC end-to-end path, mandatory physical-versus-frozen comparison, and ID/OOD SR accounting.
4. Same-tool comparison and **both** ≥20-minute 3×3 mosaics.
5. Additional tools, unseen tool instances/categories, extra model seeds, broad historical benchmark, learned grasp networks, long-horizon planner redesign.

If numerical contact problems consume the implementation budget, deliver the tested physical module, diagnostics, exact blockers, and partial evidence; do not manufacture a positive answer. A failed milestone does not justify continuing an expensive dependent pipeline without a revised resource estimate.

## 11. File map, operational requirements, and final handoff

Suggested **new** implementation paths (not existing commands to run blindly):

| Proposed path | Responsibility |
|---|---|
| `src/opportunistic_play/grasps31/` | Proposal generation, category priors, physical validation, clustering and split audit. |
| `src/opportunistic_play/envs/physical_tool.py` | Dynamic tool lifecycle, physical acquisition, current tool geometry and state. |
| `src/opportunistic_play/configs/phase31_physical_grasps.yaml` | Versioned physics/controller/synthesis/data/MPC parameters. |
| `scripts/v31/` | Smoke tests, job generation/resume, grasp atlas, metrics, comparison videos and mosaic. |
| `results/phase_3_1/` | Immutable manifests, grasp bank, raw trajectories, checkpoints, evaluation, logs, videos. |
| `docs/cross_effector_wm_3_1/` | This plan plus `METHOD_31.md`, `RESULTS_31.md`, `FAILURES_31.md`, `RUN_LOG_31.md`, `HANDOFF_31.md`. |
| `interesting_results/31/` | User-facing copies of videos/figures with a provenance README. |

Inspect and reuse `scripts/guard/launch.sh` and `scripts/guard/queue.py`; do not copy historical parallelism blindly. Recheck the current `bdex.slice` limits, available memory, and active workload. Use a single GPU trainer initially, cap simulation workers by measured RSS, and limit concurrent renderers. Record all commands and run IDs. Do not modify a shared source tree underneath active jobs without an immutable source snapshot or isolation.

Use atomic outputs on persistent disk, per-grasp/per-episode completion records, and training checkpoints with optimizer/RNG state. Existence of a directory is not proof of completion. A resume command must validate config/schema hashes and rebuild missing jobs from completed artifacts, not trust queue `.done` markers. Kill and resume a short job to validate recovery before relying on it. Do not use `/tmp` as the sole location of results or restart metadata.

Update the phase method/results/handoff at least hourly. Keep pending, partial, invalid, failed, and complete statuses distinct. No result numbers in prose without backing trial records. Document design changes with their development evidence and preserve old configurations.

Final report should answer plainly:

1. Which categories and grasp families can this gripper physically retain, and under what tested loads/material assumptions?
2. How many distinct useful grasps exist, what working parts remain available, and what was rejected?
3. How do grasp pose and affordance change the same tool's interaction with the same object?
4. How much target-task performance and retention change on held-out grasp families?
5. What are physical and frozen-tool SR in ID and OOD, their paired differences, and the acquisition-adjusted results? What does the WM contribute compared with the separate model controls?
6. Are the requested comparison and **both 20-minute mosaics** complete and verified, with matched trial slots? Link the files, SR table, and manifests.
7. What is the single most informative next step: better acquisition, contact calibration, richer grasp data, tool-state prediction, or action coverage?

Do not claim unseen-category transfer, real-world grasp reliability, or novelty of the synthesis module from this experiment. The intended result is a practical, reproducible answer to whether physically held tools can support the existing play-and-MPC research direction.
