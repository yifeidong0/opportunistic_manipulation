# Phase 2.10 — Cross-Object × Cross-Effector × Cross-Fixture Manipulation

## Autonomous 18-hour research-and-execution instruction for Claude Code

**Status:** Execution prompt. **Budget:** 18 hours of wall-clock time from start, including experiments, evaluation, rendering, and reporting. **Mode:** Work autonomously, diagnose failures, improve the pipeline, and run experiments rather than stopping after a plan. **Do not claim unmeasured improvements.**

> **Mission.** Improve a single, general, goal-conditioned manipulation system using a shared geometry-/contact-conditioned World Model (WM), an optional whole-interaction Outcome Model (OM), goal-free active play, and model-predictive control (MPC). Generalize jointly across **held objects used as tools**, **target objects**, and **0–2 passive environmental fixtures**. Evaluate **reorientation**, **repositioning**, and **full pose control** in the same benchmark scene. Specifically address the Phase 2.9 tipping/ranking and fixture-planning failures. Maintain a credible path to future sim-to-real distillation; do **not** implement real-robot deployment or distillation now.

**Target:** **≥80% episode success** on both the in-domain/training and out-of-domain/test aggregate evaluation, with flipping a priority. These are ambitious *targets*, not guaranteed outcomes. Report exact achieved rates, per-task and per-generalization breakdowns, and uncertainty intervals even when targets are missed. Do not redefine the goal, remove hard cases, tune against the test set, or declare success from development trials.

---

## 0. First read and preserve scientific continuity

Before coding, inspect the actual repository and these existing files when present:

- `CLAUDE.md`, `PHASE_2_9_RESULTS.md`, `PHASE_2_9_FAILURES.md`, `PHASE_2_9_HANDOFF.md`, `PHASE_2_9_CLAUDE.md`, `FROZEN_29.json`, `CONFIG.md`, `DECISIONS.md`.
- `envs/scenes29.py`, `configs/phase29/scenes.json`, `play/play29.py`, `models/om29.py`, `models/train28.py`, `planning/mpc29.py`, `planning/generic_primitives.py` (or actual equivalent), robot/controller interfaces, and the Phase 2.9 video and table scripts.
- Existing pre-trained checkpoints and data in `results/oplay28c/` and `results/oplay29/`.

**Measured Phase 2.9 baseline, not an assumption:**

| Existing benchmark (Phase 2.8 step trials) | Phase 2.9 frozen controller | Phase 2.8 | Important detail |
|---|---:|---:|---|
| Test target objects (15), all original tasks | **489/720 = 67.9%** | 501/720 = 69.6% | 2.9 is worse, not better |
| Train target objects (21), all original tasks | **735/1008 = 72.9%** | 757/1008 = 75.1% | 2.9 is worse |
| Test reorientation subset | **114/240 = 47.5%** | 113/240 = 47.1% | Flipping remains the major weakness |
| Privileged simulator-dynamics MPC, original test | **602/720 = 83.6%** | — | Upper bound / diagnostic, not a deployable method |
| 30-tick error on actual tipping trajectories, improved WM `wf` | **~45.3° rotation** | ~53.1° | Better average tip prediction did **not** improve closed-loop SR |

Critically, the **frozen Phase 2.9 controller retained Phase 2.8 WM `results/oplay28c/wm/a` and OM `results/oplay28c/pom/p`**; new Phase 2.9 models consistently failed to beat them in closed-loop development testing. Baseline selection is therefore not proof that 2.9 learned a better deployed model.

Known failure evidence to attack:

1. **Ranked the wrong contact:** on marginal tipping geometries (diagnostic tipping ratio ~1.2–2), learned ranking reached **28%** versus **69%** with simulator ranking on development cases; the problem is not merely absence of candidates.
2. **Tipped to the wrong final pose:** 52 test reorientation failures in 2.9 versus 42 in 2.8, often due to transition/settling prediction; yaw goals were also knocked over (83 vs 74).
3. **Fixtures currently obstruct more than they help:** with 0–3 random fixtures, 2.9 test success fell from ~73% (zero) to ~38% (three). Phase 2.10 restricts to **0–2**, but must show *positive fixture utility* rather than hide collisions by reducing the count.
4. **Possible model mismatch:** `wf` reduces tip error but overpredicts other motion; long-horizon orientation for non-tipping runs is weak. Simulating from the pre-contact pose omits the approach and may change contact onset. Tool drift contributes some error, but measured contact dynamics dominate.
5. **Planner bottleneck:** 36 generated candidates → approximately 24 feasible scored primitives; heavily arc-biased (~70%), no continuous parameter refinement; Effect Library and fixture-affordance proposals were inactive in the frozen controller. Executed retry/reflex changes traded failure types without yielding a test gain.
6. **Existing Phase 2.9 prototypes are not accepted by default:** OM with multiple-fixture support, goal head, fixture proposals, second-stage planning, and new WMs were already attempted, often without benefit. Inspect their code and diagnostic failure before repeating. Treat each as a hypothesis requiring a matched experiment.

**Do not erase or mutate** Phase 2.8/2.9 baselines or their frozen evaluations. Create a new Phase 2.10 branch/worktree and output root (suggested `phase210/` and `results/oplay210/`; adapt to repo conventions). Record the parent commit and immutable config hashes. Save a reproduction command for every figure and table.

---

## 1. Scientific questions and success criteria

Research questions (answer separately):

- **RQ1 — shared physical knowledge:** Does one geometry-conditioned WM + MPC generalize to **new held tools**, **new target objects**, and **new fixture geometry/pose combinations**, individually and together?
- **RQ2 — efficient transferable exploration:** Can historical **contact-effect** experiences improve the *data efficiency* of collecting useful play with a new held tool or fixture, beyond uniform and uncertainty-only play?
- **RQ3 — contact-event modeling:** Does explicit prediction of *support/contact mode transitions* improve tipping/settling prediction **and** the MPC's action ranking, compared with matched-capacity continuous WM?
- **RQ4 — action space and planning:** Can goal-agnostic contact proposals plus feasible multi-stage planning outperform the current arc-biased 24-candidate sampling, for *both* translation and rotation goals?
- **RQ5 — fixture utility:** Can the agent recognize when a fixture creates a useful pivot/support and when it merely blocks motion, without task/object-specific scripts?

**Primary 80% targets:** in-domain aggregate ≥80% and OOD aggregate ≥80%, computed on pre-registered, balanced task-family × scene cells, including valid runs with failures. Expose denominator and invalid-start rate. Also report train/test **for each task family**; ≥80% in *each* family is a stretch objective, not permission to conceal a poor repose or flipping score behind easy yaw/reposition trials. Demand a clear improvement over the 47.5% Phase 2.9 reorientation subset, with the exact old benchmark re-evaluated for comparability.

**Scientific success if 80% is not attained:** a reproducible, statistically credible gain in paired OOD manipulation SR and/or data efficiency; reduced event-conditional prediction error and ranking regret; concrete evidence that passive fixtures can increase success in an eligible subset. If any of these fail, provide a negative conclusion with supporting analyses.

---

## 2. Benchmark specification — freeze splits before experimenting

### 2.1 Embodiment and objects

- **Robot:** current xArm7 + parallel-jaw gripper, held rigid object treated as an end-effector; same low-level `pd_ee_delta_pose` interface and existing safety limits unless an ablation explicitly changes them.
- **Held objects / tools:** exactly **10 distinct training tools, 4 distinct held-out test tools**. Reuse existing verified tool meshes/names first; ensure 14 unique reachable/usable geometries. If a requested mesh is absent, choose a deterministic available substitute and write the actual 10+4 identities and split rationale to `SPLITS_210.json` before training. No evaluation-tool play in model training. A tool identity may be used as metadata for analysis but not as a learned ID lookup or task-specific policy switch. If the current repository already contains >14 tools, select 14 reproducibly; don't silently include the other tools in training.
- **Target objects:** **keep the actual current Phase 2.8/2.9 split unchanged:** **21 training targets and 15 test targets** (verify names/IDs from the repo). Do not replace it with an older brainstormed 15/5 split. Retain original object geometries and physics for the legacy benchmark; record any new randomization as a *separate* experiment. Avoid training on OOD target interactions, labels, or hindsight goals.
- **Goal-independent geometry representation:** mesh-derived/local point samples and contact-normal features; gravity, support relation, relative SE(3) transforms, tool reachability, target/fixture surface geometry. Avoid opaque object/tool ID memorization. Build representations equivariant/invariant to global scene translation/yaw where practical.

### 2.2 Environmental fixtures (never more than two)

- Fixture count **0, 1, or 2 only** for both play and evaluation. Use walls, steps, rails, blocks, etc. already supported, with continuous size, height, thickness, yaw, translation, and friction from the existing generator.
- Create approximately **600 training fixture configurations** and **200 held-out OOD fixture configurations** covering **1- and 2-fixture scenes**. Suggest 300 single + 300 double train; 100 single + 100 double test, with balanced types/arrangements. Additionally create a **zero-fixture control** per target/tool/goal/start family; there is no meaningful way to make 600 geometrically distinct empty-fixture configurations. Document exactly how zero-fixture controls enter the balanced overall metric.
- **OOD means distributional holdout, not just new random seeds.** Reserve pre-declared size/height/thickness/angle/relative-layout bins and/or composition types (e.g. opposing, oblique, corner) that remain physically feasible but are absent from training. Keep a separate unseen **in-domain fixture validation set** sampled from *training ranges* with new seeds. Disjoint canonical geometry/pose signatures across train, validation, OOD. Hash every scene; prevent near-duplicate leakage by a minimum separation in normalized continuous parameter space. Add explicit tests for split disjointness.
- **Fixture geometry is a set, not “nearest wall”:** models and proposals must support 0–2 entries via permutation-invariant attention/pooling with presence masks; include tool–fixture, target–fixture, and, when useful, fixture–fixture relative geometric/contact features. No fixed slot-order bias. Reuse or repair `models/om29.py` multiple-fixture support rather than recreating it blindly.
- Record **useful fixture condition**: whether a collision-free, potentially goal-achieving contact transition is physically available. Compare matched **same object/tool/start/goal with and without a useful fixture**. If the fixture obstructs it, report obstruction explicitly instead of mislabeling it as beneficial.

### 2.3 Three goal families — same environment, one general action space

Represent all goals with a single masked goal specification, **not three separately hardcoded controllers**:

| Task family | Objective | Primary success gate, proposed defaults |
|---|---|---|
| **Reorientation** | reach target orientation; target xy position is free within workspace | geodesic SO(3) orientation error ≤ **30°** for ≥**3 ticks** after genuine interaction, stable and supported; maintain legacy Phase 2.9 threshold on original benchmark |
| **Reposition** | reach target xy (or a valid reachable 3D target if supported); orientation unconstrained | planar COM target error ≤ **5 cm** (report also 3 cm), stable/supported for ≥3 ticks; orientation must not trigger loss or unsafe fall |
| **Repose** | reach both target position **and** orientation | simultaneous position ≤ **5 cm** and SO(3) error ≤ **30°**, stable/supported for ≥3 ticks; this is the hardest family |

The 5 cm positional threshold is a *starting proposal*, not an unexamined standard: calibrate to object sizes and reachable scene geometry **before looking at results**, record both absolute cm and object-size-normalized errors, then freeze. Use symmetry-aware orientation distance only for objectively physically symmetric shapes; preserve original metric when comparing old trials. Require nontrivial start-to-goal separation (avoid goals already met at time zero).

- Keep the original **300 controller-tick / 30-second** horizon, the same contact-force and workspace stops, and identical validity definitions for fair comparison with Phase 2.9. If repose needs a longer horizon, report a clearly separated 400-tick sensitivity study; do not silently relax the main budget.
- Goal sampling: orientation-only yaw 90/180 and pitch/roll/reorientation; translation-only near/far/lateral directions; pose goals combine position and rotation, including goals needing contact-mode changes. Balance easy and hard cases, object shape/aspect ratio, fixture count, and available tool workspace.
- Reject a start/goal only via **predeclared geometric validity/physical feasibility checks independent of tested algorithm outcomes**. A simulator oracle may quantify an upper bound on a representative subsample, but may not retrospectively filter failures out of the official benchmark. Report invalid starts separately and use the same valid-trial manifest for paired methods.
- Continue to domain-randomize the **target's initial pose and placement** if already enabled; inspect first. Expand randomization only inside collision-free/workspace-safe bins, including near-pivot and near-fixture states. Randomize held-tool start pose when feasible; record which nuisance variables are controlled.

### 2.4 Generalization matrix and test firewall

Publish a compact matrix indexed by **target train/test × held-tool train/test × fixture in-domain/OOD**, separately for all three task families. Include zero-fixture control as a separate stratum. Also report single-axis OOD, double-axis OOD, and joint triple-OOD; use stratified reproducible subsets if a full Cartesian product is too expensive.

**No development on held-out test identities or 200 OOD fixtures.** Training/validation can use training identities with held-out starts and the in-range fixture validation set. Once methods/hyperparameters are selected, freeze `FROZEN_210.json` and evaluation manifests before running official test. If historical test results have influenced ideas, acknowledge the reused test set and avoid claiming fresh test independence.

---

## 3. Method — improve as a coherent system, not disconnected patches

Keep the general pipeline:

**Goal-free, geometry-aware play → reusable contact-effect experiences → shared contact-aware WM (+ OM) → goal-conditioned, feasible MPC → closed-loop execution.**

The same trained models and primitive interfaces must work across the three goal families. Goals enter the planner score; do not silently train one pose controller, one translation controller, and one flipping controller.

### 3.1 Efficient active play: uncertainty + effect coverage + contact transitions

**Implement at least two genuine train–explore–retrain iterations** if compute permits; save intermediate checkpoints. Warm-start from the existing admissible training-only data/checkpoints, but ensure that no examples from held-out tool or target identities, or OOD fixture bins, enter the 2.10 training set. Audit legacy data provenance and partition it correctly first.

Each iteration:

1. Train/update a calibrated **WM ensemble** on current eligible play (`K = 3–5` members if resources permit; preserve the original ensemble size and report changes). Hold a separate validation split by **episode/scene**, not shuffled ticks.
2. From physically feasible contact primitives (sampled locally or retrieved), compute predictive **epistemic disagreement** (ensemble variance normalized per state dimension, horizon, and local data density). Do not reward arbitrary high force or intrinsically unpredictable impact noise. Calibrate disagreement against empirical held-out prediction error; clip saturation/outliers.
3. Estimate novelty of **realized/predicted effects**, not command diversity: object relative SE(3) motion, slide vs pivot vs tip vs settle, fixture-contact participation, support change. Use coarse quantized/binned effect signatures plus continuous kNN distance for bounded density estimates. Use task-neutral coverage axes; translation and orientation both matter.
4. Add **contact transition novelty**: support graph/contact pair changes such as no external contact → fixture contact → stable pivot → release/settle. Generate labels from simulator during training; use model predictions or allowed observations at runtime.
5. Rank candidates, execute safely in simulation, log **attempted and realized** effects and reasons for failure, and update ensemble, effect archive, and coverage statistics. Use one *actual* continuation per branching decision, while counterfactual proposals may be simulated for labels **only in training** and are accounted for in compute/interaction budgets.

Use a normalized score with explicit safety gating:

\[
S(a\mid s)=\lambda_u\,\bar U(s,a)+\lambda_n\,\bar N_{\rm effect}(s,a)+\lambda_c\,\bar N_{\rm transition}(s,a)+\lambda_t\,\bar T(s,a;\mathcal L)-\lambda_r\,\bar R_{\rm unsafe}(s,a).
\]

- Normalize each term using **fixed development-set robust percentiles** (e.g. median and IQR/5–95% clipping), log raw and normalized values, and validate that one term does not swamp all others. Risk is a **hard exclusion** for anticipated collision/force/workspace violations; soft risk penalty only for safe survivors.
- Default exploration mix (tune only on training/development): approximately **20% uniform feasible contacts, 25% uncertainty-only, 35% effect/transition novelty, 20% transferable-library-guided**. Maintain a **floor of 20–30% fixture-engaging proposals** when a fixture is geometrically reachable and safe so archive attraction cannot systematically suppress step/wall interactions. Preserve random feasible exploration to prevent collapse.
- Rotate exploration priority among translation, tilt, yaw, support transitions, and recovery/settling rather than maximize only tipping. No hidden benchmark goal labels in goal-free play.
- Monitor **realized** outcome coverage, useful contact transitions, true tip counts, unsafe rate, new-tool transfer gain, and WM error **per play tick and per simulated counterfactual**; not only raw candidate-score novelty.

**Critical prior negative result:** an earlier shared archive-guided play method transferred *common* effects but suppressed valuable step contacts on some tools. A transferable event is not necessarily a *useful* or *reachable* event for the new tool. Do not simply increase an archive similarity reward. The transfer term below must explicitly combine reachable geometry, uncertainty/gap in the new domain, and reliability, and must be tested against uncertainty-only and independent play.

### 3.2 Contact-effect library: transfer relationships, not tool IDs

Represent each interaction approximately as

\[
e_i=(G_i^{obj},G_i^{eff},G_i^{env},c_i,\theta_i,\Delta s_i,m_i,q_i),
\]

where:

- `G_obj`, `G_eff`, `G_env`: local geometry patches / normals / curvatures and relative frames around actual/potential contacts (tool, target, table, 0–2 fixtures).
- `c`: contact points/normals, relative transforms, contact wrench direction or a geometric wrench proxy (do **not** require privileged simulator contact impulses at inference).
- `θ`: **general** parametrized primitive, with correct action frame; `Δs`: **realized** object translational/rotational effect and settling; `m`: observed mode/event sequence; `q`: validity, reachability, safety and outcome-confidence metadata.

Prefer local-frame embeddings and relative contact transforms so a concept like “side contact against a passive support creates a pivot” can transfer from box-like to different tool geometries. Avoid categorical IDs or blindly replaying trajectories in world coordinates.

**Define transferability explicitly.** For archive event `e` and a candidate action `a` in a new scene, score (i) local geometry/contact-frame similarity, (ii) **IK and collision-free approach feasibility**, (iii) alignment between desired *effect/coverage gap* and the archived effect, (iv) reliability estimated from actual outcomes, and (v) confidence calibrated by domain distance. For example:

\[
T(a;\mathcal L)=\max_{e\in\mathrm{top}k}\Big[\operatorname{sim}_{geom}(a,e)\cdot p_{feasible}(a)\cdot p_{effect}(\Delta s_e\mid a)\cdot (1-\mathrm{coverage}_{new}(\Delta s_e))\Big].
\]

This is a *design starting point*, not an instruction to trust uncalibrated multiplied probabilities. Implement a transparent nearest-neighbor baseline first, assess whether transfer predicts **actual** effects in leave-one-tool-out tests, and only add a learned retrieval embedding if it improves calibrated transfer precision. Scale/warp candidate contacts to the **new** tool/object geometry; reject physically unreachable remaps.

**Data-efficiency experiment (mandatory):** from an identical initial shared WM and the same fixed base dataset, adapt to a held-out *training* tool or reserved *training* fixture type using **equal new interaction budgets**:

- A: uniform feasible goal-free play;
- B: ensemble-uncertainty-only play (Plan2Explore/CEE-US-inspired);
- C: uncertainty + effect/contact-transition coverage **without** transfer library;
- D: C + cross-effector **contact-effect transfer library**.

At minimum plot downstream SR and event-conditioned WM error against **0 / small / medium / full** added play ticks (choose amounts fitting compute, e.g. 0/25k/75k/150k per comparison setting; document exact actual counts). Use ≥2 independent data-collection seeds when feasible; preserve one fixed evaluation panel. For strictly **zero-shot** held-out tools, no extra tool-specific play and no model adaptation is allowed; few-shot curves are separate. Plot useful fixture-contact counts and tip/translation coverage by budget. **Efficiency = fewer interactions to reach a matched SR/error**, not just better final SR after collecting more data.

### 3.3 Event-structured WM — test a simple hypothesis before large refactor

The existing continuous dynamics learns one-step updates but struggles around tipping, impact and settling. Evaluate an **auxiliary event predictor and event-conditioned transition model**, retaining a direct continuous fallback:

\[
p(m_{t+1}\mid s_t,a_t,\mathcal G),\qquad
p(s_{t+1}\mid s_t,a_t,m_{t+1},\mathcal G).
\]

Suggested **generic, overlapping or hierarchical** event labels (not rigid mutually exclusive object-specific rules):

- `stable_support`, `slide`, `pivot_about_support`, `support_transition/tip`, `impact`, `settle`, `no_external_contact`.

Obtain labels from existing simulator contact manifolds, support geometry, relative velocity and finite-difference motion during **training**; audit 100+ visualized/contact traces, boundary events and class balance. A support transition should be defined mechanically (change of load-bearing support region/contact graph), not just thresholding final orientation. Modes may overlap (e.g. pivot + wall contact) or be uncertain; use multi-label heads or a factorized latent contact graph rather than forcing false one-hot classes.

Start with the cheapest promising variant:

1. **Matched baseline**: continuous WM with same training data/capacity, and the current 2.8 deployed WM.
2. **Multi-task event WM**: existing continuous prediction + auxiliary event/contact classification heads and class-balanced losses. Retain original state predictions.
3. **Event-conditioned mixture (only if #2 works):** predict event probabilities and event-conditioned residual dynamics. During free-running rollout, **marginalize or sample predicted events**, not true simulator labels; protect against exposure bias. Calibrate probabilities and event onset timing.

Use rotation-aware SO(3) losses and **multi-horizon rollout losses** weighted for the first true mode transition, the near-threshold tipping band, and post-impact settle; do not indiscriminately upweight every tipping trajectory so much that non-tip accuracy collapses as in 2.9. Monitor contact/velocity impulse plausibility and 10/30/60 tick errors with error percentiles, not only means.

**Go/no-go gates before integrating into MPC:**

- Significant improvement in **30-tick actual tipping rotation error and transition timing** on held-out development episodes, ideally from ~45° toward ≤30°, **without** substantially degrading no-tip 30-tick error.
- Lower ranking regret or higher top-choice success on matched *current-planner* candidate sets (not a different proposal distribution).
- Better closed-loop results on reserved training-object/dev starts; if offline loss improves but ranking/closed-loop performance worsens again, keep the existing WM and report negative finding. Model predictive loss alone is **not** the criterion.

Check the cost and benefit of a short stochastic particle/ensemble rollout around uncertain events versus a deterministic mean (a mean may represent a physically impossible halfway tip). Do not add a huge network by default; test whether **event structure** rather than parameter count helps.

### 3.4 Whole-interaction OM: encode all fixtures and predict decision-relevant outcomes

Audit existing `om29.py` first: it reportedly already has multi-fixture features and a goal head but did not beat the old OM. Determine whether the problem was architecture, feature order, labels, calibration, or **train/test distribution mismatch in candidate actions**.

- Input should include **all 0–2 fixtures** as a masked unordered set with target/held-tool relative geometry and likely contact accessibility. Avoid using only the nearest box.
- Predict *settled* SE(3) outcome distribution, duration, expected peak/sustained contact force, failure/feasibility, event/transition probabilities, and a goal-independent representation of effects. A goal-conditioned score may be applied on top; do not require a separate model for reorientation/translation/repose.
- Train/calibrate on **the planner's actual candidate distribution**, including hard negatives near the tipping threshold, obstructed tool paths, cases that tip to the wrong pose, and the tool's actual post-contact motion. Avoid hindsight-label or synthetic-goal leakage.
- Test on an immutable **shadow candidate-ranking dataset** collected from valid development states. For candidates with expensive simulator outcome labels, use exact same initial state and same executed trajectory/controller in shadow mode; that simulator is used only **offline** as an oracle diagnostic, never by deployed MPC.
- Explicit ablations: WM only; OM only; old WM+OM blend; new WM+OM blend. Learn/calibrate or search the 0.25/0.75 mixing weight on validation, not test. If OM fails to improve selection, simplify or remove it rather than keeping it for appearance.

### 3.5 Unified, goal-agnostic action primitives and MPC improvement

Keep the same 6D effective TCP delta-pose low-level control (7th jaw command fixed for welded held tool), with a high-level primitive defined in the object's or a local interaction frame: contact point, approach, post-contact direction/length/depth/speed, optional tool rotation, optional second motion segment, and optional pivot-following arc. These are **general motion parameters**; goal enters through scoring.

**Do not** continue relying on a fixed 70% arc proposal mixture across all tasks. Use a balanced, adaptive proposal generator:

- Uniform feasible contacts (exploration/fallback).
- Geometric contact-effect/torque proposals (rotation *and* translation).
- Retrieved, **transferred** effect-library contacts, mapped to current contact geometry.
- Fixture-conditioned proposals (approach-support, slide-to-contact, pivot, release/recontact) derived from **generic contact relations**, never hardcoded “cube + particular step = flip.”
- Short learned proposal prior trained from successful and informative play (optional if time remains). If time-limited, do **library retrieval + geometric proposals** before training an expensive diffusion/transformer policy.

**Proposal diagnostic:** measure feasible/goal-progressing proposal coverage separately from selection/ranking accuracy. For hard marginal tipping development states, label the same candidate set through offline simulator rollout and quantify (i) fraction with any winning candidate, (ii) top-1 reach rate conditional on such a candidate, and (iii) regret to oracle best candidate. Require a meaningful increase (target conditional top-1 ≥20% on a predeclared sufficiently large subset) before an expensive full closed-loop comparison; check the comparable Phase 2.9 ranking statistic rather than mixing definitions.

**Continuous refinement:** implement a bounded, collision-/IK-checked **CEM-like local optimizer** over continuous primitive parameters (`s` via local surface neighborhood, approach, post-contact vector/length, depth, orientation/arc, segment durations). Start from diverse top proposals and refine with **1–2 small CEM rounds**. Treat discrete contact mode/second-leg/fixture choice as a separate outer choice; never interpolate through invalid or penetrating actions. Handle angular coordinates and surfaces correctly. Compare **equal WM scoring budgets** (e.g. 24 scored proposals total) and, separately, a compute/performance frontier with extra budgets (e.g. 24/48/96 WM evaluations). Log actual wall time; no free extra simulator calls for our method.

**Planning contact transitions rather than only instantaneous goal decrease:**

- Use shallow horizon-2 beam search or conditional second-leg proposals **only after verifying** that single-stage candidates reach useful intermediate contact modes.
- Score a state with a **goal-error term** and a **task-agnostic reachability/contact affordance potential** for future progress (support contact, feasible pivot, low-risk recovery). An intermediate action may intentionally move away from the final goal when it reliably unlocks a later action; penalize loops and contact-mode dead ends.
- Explicitly score fixture collision risk and object pinning using 0–2 fixture geometry; an environmental constraint is not always an affordance.
- Use predicted post-action resting/stability, not just maximum transient tilt. Ensure final state is settled enough for the requested goal.
- Keep replanning and safety reflex closed-loop with measured states. Test the gap between commanded TCP and reached TCP, the 40-tick WM rollout and up-to-90-tick primitive execution, pre-contact travel omitted from model rollout, and force-triggered backoff. Either model these consistently or restrict model predictions to the actually executed portions. No silent simulated teleport to pre-contact during evaluation.

### 3.6 Unified goal scoring and feasibility

Define goal masks `g = (p*, R*, mask_p, mask_R)` and scale normalized errors consistently:

\[
J_{goal} = w_p\,mask_p\,\rho_p(\|p-p^*\|/d_{tol}) + w_R\,mask_R\,\rho_R(d_{SO(3)}(R,R^*)/\theta_{tol}).
\]

Add task-independent safety/contact feasibility, expected settled state, progress probability, uncertainty/risk and time terms. Do not choose weights that make an easy orientation-only action beat a required full-pose action by ignoring the positional mask. For full pose, success is a **joint** condition; optionally include lexicographic/satisfaction-based weighting to prevent orientation improvement from hiding worsening position. Report actual costs and calibration.

---

## 4. Why this must transfer to real hardware later (design constraints, not deployment)

Do not implement sim-to-real, real robot calibration, or policy distillation in this phase. **Do** make choices now that preserve that route:

1. **Observation boundary:** enumerate inputs currently available only as simulator truth (target COM pose/twist, exact collision mesh/shape, mass/inertia/friction, contact impulses/modes, force). Introduce a clean observation/geometry adapter contract (`observed pose/estimated velocity, tool TCP/transform, sensed or inferred geometry, fixtures, optional wrench`), with timestamps and missing-data masks. Privileged signals may supervise WM/event labels but must not be mandatory for policy inference.
2. **Robustness:** optional light evaluation under realistic pose/rotation noise, geometry perturbations, latency, small tool-grasp transform error, friction/mass uncertainty, and variable controller tracking. Keep this clearly separate from the clean-sim official benchmark. Do not waste the core 18-hour budget on photorealism.
3. **Safety:** use feasible position/velocity targets, conservative workspace and collision guards, contact-force limit ~45 N reflex and 80 N stop as current simulated policy, logged with measured vs commanded values. Do not design an action that requires direct force control, unmodeled perfect instantaneous TCP tracking, exact friction identification, or hardcoded contact wrench sensors.
4. **Distillation-readiness:** log compact `(observation history, goal mask, candidate/primitives, selected action, predicted effect, actual effect, events, safety)` records suitable for later behavior cloning or DAgger-like distillation of WM+MPC. No implementation of student policy now.
5. **Physical parameter variation:** preserve causal correctness of contact dynamics. Document simplified convex-hull collisions and approximate uniform density in the existing simulator; avoid presenting sim-only performance as real robustness.

---

## 5. Baselines and evaluation — prioritize credible, matched comparisons

### Mandatory baselines / ablations

1. **Phase 2.9 frozen controller** and **Phase 2.8** on the *original unchanged* benchmark; rerun on new task families only after adding goal interfaces fairly (label these as adaptations, not exact historical results).
2. **Continuous WM vs event-auxiliary WM** with matched data and comparable model capacity; report 10/30/60 tick error conditional on stable/sliding/pivot/tip/impact/settle.
3. **Exploration:** uniform, uncertainty-only, effect/transition novelty, +cross-effector transferable library (matched play ticks, identical base data and validation panel).
4. **Planner:** original proposal mix vs balanced/library proposals; no-refinement vs CEM, and WM-only vs WM+OM. Separate proposal **coverage** from ranking.
5. **Fixture features:** nearest fixture vs unordered all-fixture set (where applicable), and fixture-aware risk/affordances on/off. Include 0/1/2 count breakdown and matched beneficial/obstructive fixture comparisons.

### Optional if compute allows

- Simulator-dynamics MPC oracle on a **small fixed development subset** for an upper bound on planner headroom; never use online in final method and never imply privileged oracle deployment.
- Separate-per-tool dynamics versus shared WM for a small, matched comparison to isolate transfer.
- Test-time noise/latency sim-to-real-readiness sensitivity.

### Statistics and reporting

- Official metrics: numerator/denominator SR; paired difference to baseline with confidence intervals (bootstrap over object/tool/scene clusters or appropriate paired method), not only independent standard errors; stable success, goal errors, ticks, MPC wall time, peak/sustained contact forces, safety stop, blocked/pinned, incorrect tip/settle, invalid starts.
- Breakdowns: orientation yaw 90, yaw 180, pitch/roll/flip; translation direction/distance; repose; target train vs OOD; tool train vs OOD; fixture in-range vs OOD; count 0/1/2; single/double/triple OOD; marginal tipping regime; physically useful vs obstructive fixtures.
- Primary tests are **locked once**. If more testing is done after viewing OOD performance, label it iterative/adaptive, not a new independent final result. Do not select model checkpoints on test data.
- Use identical initial states, tools, fixture config, goals, physics seeds and safety limits in paired comparisons. Rendered re-simulation has known sensitivity: counted metrics come from headless evaluator; visualize logged states, or re-run only with a verified outcome match. Report mismatch rate.

---

## 6. The exact 18-hour autonomous execution schedule

**Start an elapsed wall-clock timer immediately**, log start/deadline in `RUN_LOG_210.md`, and run autonomously until the budget expires. These allocations are defaults; use the decision gates to reallocate time toward demonstrated improvements. Avoid idle intervals and avoid launching experiments that cannot finish and be evaluated within the deadline.

| Time from start | Deliverable | Go/no-go decision |
|---|---|---|
| **0:00–1:30** | Repository audit, read 2.9 evidence, baseline smoke tests, inventory of meshes/tools/fixtures, compute/memory check, safe branch, concise `PLAN_210.md` | If baseline reproduction fails, fix this before new learning |
| **1:30–3:00** | Implement/freeze 10+4 tool split, 21+15 target split, 600/200 fixture configs, 0–2 rule, 3 goal families, test-fence checks, static evaluation manifests | Validate physically meaningful goal starts and no leakage; pilot with old controller |
| **3:00–4:30** | Build shadow decision suite from hard marginal tipping and fixture-blocking training/development states; classify proposal coverage vs ranking vs event prediction failures | Choose highest-value bottleneck instead of indiscriminate changes |
| **4:30–8:30** | Run matched-budget play arms and **at least two** train/explore iterations if feasible; effect archive transfer ablations with periodic WM checkpoints and data-quality plots | Stop/deprioritize library transfer if it decreases useful fixture contact or error/SR at matched budgets |
| **8:30–11:30** | Train/evaluate continuous baseline + event-auxiliary WM, test calibrated OM all-fixture inputs where useful; shadow ranking and state-rollout comparisons | Adopt only variants improving predictive **and decision** metrics |
| **11:30–14:00** | Implement/benchmark general proposal mix, fixture-risk gating, short multi-stage/contact planning and bounded CEM if justified; paired closed-loop development selection across 3 tasks | Do not keep costly refinement unless paired gains exceed noise |
| **14:00–16:30** | **Freeze** best defensible config, official locked evaluation on predeclared matrix, regenerate all tables and failure analysis; compute robust confidence intervals | No test-driven changes after freeze |
| **16:30–18:00** | Artifact/figures/videos, checked 2×3 mosaic, complete result + negative results + run log, reproducibility package and handoff | Deliver scientific evidence even if goal 80% is missed |

**Self-improvement loop (must run continuously at each stage):**

`observe bottleneck → formulate one falsifiable hypothesis → implement smallest controlled variant → test on fixed dev cases → inspect failures → retain/revert → log decision → continue`.

Every ~30 minutes update `RUN_LOG_210.md` and experiment/status data for the artifact. For any material change, write a one-line hypothesis, exact config/checkpoint, comparison and decision in `DECISIONS_210.md`. Save failures, not just wins.

**If compute is slower than expected:** prioritize (1) locked benchmark and 2×3 videos; (2) proposal ranking/feasibility improvements; (3) one clean matched exploration comparison; (4) event-WM auxiliary-head comparison. Defer expensive learned proposal-policy training, large multi-stage beam search, and optional disturbance studies. A smaller complete study with full evidence is preferable to many partially trained models.

**Operational resilience:**

- Use checkpointed, idempotent scripts with predictable job IDs/seeds, progress logs, OOM/kill detection, retry and resume from disk; do not lose hours of work due to a reboot or CPU/GPU scheduling problem. Verify actual machine capabilities first; don't assume GPU vector simulation is available. Avoid exhausting GPU memory or running heavy render/training jobs simultaneously without a resource budget.
- Stop experiments early when gates fail, **not** because the run is difficult; use remaining budget on the next highest-value hypothesis. Maintain the best verified model checkpoint/config, not simply the most recent one.
- Each run is tied to a snapshot of code/config/data splits. Use immutable seeds/manifests for comparisons. Preserve `FROZEN_29.json` and 2.9 data. All training tests and visualizers should work from a fresh checkout with documented commands.
- Strict **18-hour wall-clock limit**. Reserve final 90 minutes for evaluation provenance, artifacts, and final writing; never make a last-minute unverified modification to the frozen controller. If compute ends early, extend useful matched ablations while keeping final time reserved.

---

## 7. Artifact, paper-quality presentation, and exact 2×3 videos

Follow the clarity, labeling, and provenance standards of the Phase 2.9 artifact; use a clean reader-first layout akin to `https://play-policy.github.io/` **as a design reference, not a style/content copy**. Create a **new** Phase 2.10 artifact, update it approximately every 30 minutes if the setup supports it, and ensure the final artifact can be rebuilt from local scripts/data. Name models unambiguously rather than `w1`, `wf`, `m3` in public-facing legends.

**First screen** must show: the research question, a 3-step method overview, three task families, current train/ID and test/OOD SR with numerators/denominators and comparison against Phase 2.9; clearly mark new-task metrics as not directly comparable to the old orientation-only tasks. No inflated claims or hidden unsuccessful variants.

### Mandatory **2 rows × 3 columns** qualitative video panel

Create **six video cells** with matching representative task scenes and two distinct display styles:

| | Reorientation (especially flipping) | Reposition | Repose (position + orientation) |
|---|---|---|---|
| **Top row — Clean** | Real execution, object/goal visible | Real execution, target position visible | Real execution, full goal ghost pose visible |
| **Bottom row — Force annotated** | Same trial; force magnitude + contact timeline | Same trial; force magnitude + contact timeline | Same trial; force magnitude + contact timeline |

- Each column's clean/annotated clips must be the **same counted, logged episode** (or verified exact replay), synchronized timestamps/frames and matching outcome. Show held tool, target, 0–2 fixtures, start and goal, outcome/label, and scene metadata without overwhelming the view.
- Annotated bottom row: time-varying contact force (N), markers for 45 N retreat/80 N safety stop if triggered, contact locations/normals or mode labels where available, and selected primitive phases. Label **simulated** force versus modeled/estimated force distinctly; do not imply a real F/T sensor.
- Include at least **one meaningful fixture-assisted tipping** example if actually demonstrated. If none succeeds, show the clearest counted failure and explain why; never stage a fake success. Include additional **success/failure** galleries over train/ID and OOD, with selection rules and manifest (not cherry-picked demonstration without context).
- Beyond the 2×3: include (i) a **planner-at-work** video with candidate paths, predicted vs measured resulting pose and scored choice; (ii) 2.9 vs 2.10 **same-scene paired** clip when reproducible; (iii) short **play coverage** sequence demonstrating actual diverse contact events; (iv) a clear WM-vs-simulator contact-transition prediction visualization.

**Required quantitative figures:**

1. Train/ID vs test/OOD SR for all three task families, with error bars and 2.9 legacy baseline where comparable.
2. 3-axis generalization heatmap/table across tool × target × fixture train/OOD.
3. Data efficiency curves: downstream success and WM event prediction error vs **additional play ticks**, uniform/uncertainty/coverage/transfer.
4. Mode-conditioned 10/30/60-tick prediction and event-onset accuracy (continuous vs event WM).
5. Primitive proposal coverage vs top-1 ranking regret, including marginal tipping and fixture-obstructed subsets.
6. Fixture benefit plot for **0 / 1 / 2** and paired eligible same-scene-without/with fixture.
7. Failure taxonomy (never tip / wrong settled pose / yaw knocked over / blocked/pinned / no progress / safety / invalid).

Every figure/video has **method names**, short descriptions, exact counts/units/seeds, model checkpoints and a link/path to its underlying numeric record. Distinguish “ours: shared event-aware WM + contact-effect-guided MPC” from “Phase 2.9 frozen WM+OM MPC”, “continuous WM baseline”, “uniform play”, “uncertainty-only play”, “oracle simulator dynamics”, etc. Do not rename an oracle to a deployable baseline.

---

## 8. Deliverables and final report template

Produce these or repo-convention equivalents:

```text
PHASE_2_10_RESULTS.md        # 2-minute verdict, hypotheses, exact tables, failures, ablations, limits
PHASE_2_10_FAILURES.md       # grouped by task × tool × object × fixture; diagnosis with evidence
PHASE_2_10_METHOD.md         # concise paper-ready pipeline, WM/OM/MPC I/O and novelty boundaries
PHASE_2_10_HANDOFF.md        # reproduce/resume/train/eval/render commands, paths, next experiments
PLAN_210.md                 # updated executable plan and decisions against milestones
DECISIONS_210.md            # hypothesis -> controlled comparison -> adopt/revert, including negatives
RUN_LOG_210.md              # timestamps, resources, failures, restarts, status updates
SPLITS_210.json             # 10/4 tools, original target 21/15, fixture 600/200, seed hashes
FROZEN_210.json             # immutable official controller, checkpoint hashes and evaluation protocol
results/oplay210/...         # immutable raw rollouts, play budgets, checkpoints, tables, plots, videos
scripts/...                 # one-command resume, eval, table, video, artifact generation
```

**Final results report must explicitly answer:**

1. Did we achieve **≥80% train/ID and ≥80% test/OOD overall**? What are reorientation, reposition and repose SR separately? What happened specifically to flips?
2. Did the **new trained model actually get selected** and improve closed-loop SR versus 2.8/2.9? If not, why not? (Avoid the 2.9 situation where model-prediction improvements did not reach the frozen controller.)
3. Did uncertainty/effect/transition play yield more **useful** data per interaction than uniform exploration? Did **cross-effector effect transfer** add value beyond uncertainty and coverage alone? Include budgets and confidence intervals.
4. Does the event-structured WM improve **contact-mode transitions, tipping and settling**, and does that translate to improved candidate ranking and MPC SR rather than just lower loss?
5. Does using two fixtures as a **set**, coupled with explicit feasibility, improve held-out fixture combinations, and can passive fixtures **help** rather than obstruct? Which combinations hurt, and why?
6. How much is gained by contact-effect proposals, CEM refinement and two-stage mode planning, net of computation? Are improvements generic across all three tasks?
7. How much generalization remains when **held tool, target and fixture are all OOD together**, rather than separately? Are any improvements simply from more play data or looser goal criteria?
8. What are the three largest remaining bottlenecks for Phase 3, and what would need to change to move from this task to other contact-rich manipulation problems and eventually real-robot distillation?

**If no method wins, report that clearly.** Provide the best verified fallback controller, exact negative experiments, evidence-backed diagnosis, and concrete next actions. The goal is a defensible result and a genuinely general algorithm, **not a cosmetically successful demo**.

---

## 9. Literature pointers (inspiration, not claims of novelty)

- Plan2Explore: https://arxiv.org/abs/2005.05960 — exploration via predicted model disagreement.
- CEE-US: https://arxiv.org/abs/2206.11403 — model-based curiosity/novelty for object interaction.
- Dexterity from Supervised Play / PlayPolicy: https://arxiv.org/abs/2610.22340 — play → WM → proposal MPC; our pipeline shape itself is **not** novel.
- Cross-embodiment WM: https://arxiv.org/abs/2511.01177 — geometric generalization across embodiments; need explicit cross-tool scaling curves.
- HACMan: https://arxiv.org/abs/2305.03942 — object-centric contact point + motion actions, a natural action-space/model-free comparison.
- Physics-informed contact WM (PIN-WM): https://arxiv.org/abs/2504.16693 — contact-structured prediction reference.

**Paper-level claim to test, not presume:** *Transferable contact-effect representations and event-aware dynamics allow goal-free play on known object/tool/fixture interactions to accelerate planning for unseen object-as-effector and environmental-contact combinations, without task-specific scripts or task demonstrations.*

**Begin execution. Audit the repository and Phase 2.9 evidence, create the isolated Phase 2.10 branch, freeze splits and evaluation protocol, then iterate autonomously until the 18-hour deadline. Do not stop after producing another plan.**
