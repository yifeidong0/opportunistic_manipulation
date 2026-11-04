# PHASE 2.10b — Cross-Effector Transfer & Goal-Conditioned Value-Guided Play/MPC

> **Execution directive for Claude (20-hour autonomous research run).** This run is named **Phase 2.10b**, as requested. It implements the two main research hypotheses for the **Phase 2.11 research iteration**. Use `210b` in file/experiment names and refer to the conceptual research iteration as 2.11 where useful. Do not accidentally launch a different 2.10 or reuse its output directories.
>
> **Main goal:** establish two *falsifiable methodological contributions*, improve cross-effector × cross-object × cross-fixture generalization, and target **>=80% success rate independently on in-domain (ID) and out-of-domain (OOD) official MPC evaluations**, while preserving the three task families. The 80% goals are aspirations, never grounds for selectively filtering difficult yet valid goals or hiding negative findings.
>
> **Time:** hard **20-hour elapsed wall-clock budget** from actual launch. Start immediately; work autonomously and continuously, checkpoint, self-correct from evidence, and spend the last 2–2.5 h on locked evaluation checks, reporting, reproducibility, and a **new standalone artifact**. No unattended overrun.

## 0. Context and non-negotiable scientific honesty

We study **borrowed dexterity**: a simple parallel-jaw gripper can use a grasped everyday object as an effector, combined with passive contacts against a table or fixture, to perform contact-rich operations commonly associated with dexterous hands. A fixture may supply reaction forces, pivot/support points, and passive motion constraints. **Current experiments do NOT yet establish positive fixture utility**; treat this as an explicit unproven research question.

Phase 2.10 facts to reproduce and improve upon, without exaggeration:

- Official frozen success: **60.6% overall, 63.6% ID, 60.0% OOD**, versus Phase 2.9-derived baseline **59.2% overall** (on the old benchmark; **not comparable numerically** to the new random-goal benchmark without rerunning baseline).
- Task difficulty: reorientation ~60.7%, reposition ~88.5%, repose ~32.8%; flips and conjunctions are hard.
- The 2.10 same-budget new-effector adaptation study compared uniform, model disagreement, effect novelty, and source-library transfer. **Transfer did not beat uniform** on downstream success or 30-tick WM error. There was only one collection seed, few tip-validation trajectories, and a uniform validation distribution.
- A larger/better WM improved predictive metrics without corresponding large MPC gains. The 2.10 planner often lacked useful candidate contacts. Increasing proposals to 48 and CEM did not clearly help on the small development sets.
- On paired scenes, fixtures generally **reduced** rather than improved success. Do not say fixtures are helpful until measured.
- Previous development selection overfit small panels. Do not use the untouched official test to choose a controller.

**Your main two independently validated hypotheses:**

**H1 — Transfer-guided efficient play.** Contact-rich experience from source effector(s) A can identify useful *contact effects and contact-mode transitions* and help a new effector B acquire better dynamics and downstream success with **fewer B interactions** than uniform, uncertainty-guided, and the old cross-tool library baselines. The gain must stem from physically grounded transfer, not simply extra data or copying A's trajectory.

**H2 — Goal-conditioned value for efficient play and MPC.** A goal-conditioned value/reachability model trained **from goal-free play** can (a) guide informative self-supervised play and (b) improve **MPC candidate action generation, pre-ranking and/or multi-stage terminal scoring**, especially for contact-rich transitions. Test its use for play and MPC separately; never conflate the effects.

**Secondary research questions (support H1/H2, not replacements):** Does a 0/1 fixture create demonstrable *positive utility*? Can contact-mode-aware multi-stage planning and fixture-affordance proposals raise candidate coverage, reduce completion ticks, and solve stable random pose goals? What is the benefit of larger proposal budgets (24/48/96/192) and execution limits (300–800 ticks)?

## 1. Preserve the core pipeline; specify every input/output

Retain the **geometry-conditioned shared cross-effector × cross-object × cross-fixture WM**, current outcome model (OM), contact proposal library, MPC, physics and safety reflexes unless an ablation justifies change. Existing reference implementation uses rigid object COM pose/twist and tool TCP pose/twist as dynamic state, object/tool sampled mesh geometry, fixture geometry (boxes), and normalized 7D robot control at 0.1s resolution; current deployed WM is a seven-member ensemble. Verify exact current code before altering it. Do **not** invent sensor-based point clouds or use ground-truth simulator contact impulses at inference time.

Describe and log:

| Model/component | Inputs | Outputs | Use |
|---|---|---|---|
| Cross-effector WM | state, candidate action, target geometry, effector geometry, 0/1 fixture geometry, inferred observable contact/support context | next state / multi-step rollout, ensemble uncertainty | predict physical consequences |
| OM | same context plus complete contact primitive | end-state/effect and calibrated uncertainty | cheap proposal pre-evaluation |
| Contact-effect atlas | source play transitions: object-frame contact geometry, contact mode, relative motion, effects, source tool geometry | retrieved transferable *effect hypotheses* / feasibility priors | guide B exploration and propose intermediate effects |
| Goal-conditioned V or Q | state, masked goal, held effector, target object, fixture geometry/contact context (no IDs required) | discounted reachability, finite-horizon success, or action reachability | play goal selection, cheap candidate ranking, MPC terminal value |
| MPC | observation + goal + WM/OM + proposal prior + optional V/Q | feasible primitive/7D control and receding-horizon execution | achieve goals while respecting force/safety |

All public explanations must distinguish WM, OM, V/Q, source atlas, proposal generator, planner, and simulator oracle.

## 2. Mandatory revised benchmark — implement and freeze early

### 2.1 Splits and held-out generalization

- **Held tools:** expand to **15 training tools and 5 strictly held-out test tools**, geometry-stratified and physically usable with the existing gripper; include sufficiently different functional surfaces and tool shapes. Preserve prior held-out tools if possible; **never move a previously evaluated test tool into training without documenting and retiring its old OOD claim**. Audit mesh availability, reachability, collision setup and actual physical functionality; no performance-based exclusions. Freeze exact IDs and hashes at run start.
- **Target objects:** preserve Phase 2.10's **21 training / 15 test** split if the repository supports it. Record any necessary changes explicitly. Held-out target objects are never included in WM/V/atlas training or source adaptation.
- **Fixtures:** **exactly 0 or 1 fixture per scene**, never 2. Vary wall, step, block, rail, or other available single-fixture geometries, with shape, length, height, thickness, yaw/orientation and pose perturbations. No fake complex fixture created from several independent boxes and counted as "one" without documenting its connected geometry. Freeze ID and OOD fixture parameters/shapes; hold out meaningful geometric ranges/types where supported. No-fixture scenes are an explicit control and have no OOD-fixture label.
- Report **separate** object-ID/OOD, effector-ID/OOD, fixture-ID/OOD, combined/triple OOD and all three task-family results. Distinguish strictly **zero-shot** held-out effectors (no B play/adaptation) from **few-shot adapted** held-out effectors; adding B data is not zero-shot.

### 2.2 Three task families with random, stable, nontrivial goals

Keep **reorientation**, **reposition**, **repose** (joint orientation and position). **Do not** restrict to hand-picked Yaw 90°, Yaw 180°, Flip categories. Randomly sample desired *stable rigid object configurations* (rotation and/or planar COM position), with predeclared strata spanning yaw, out-of-plane rotations, and stable-face changes; report rotation-axis, angle, support-face transition, fixture and object aspect ratio. A genuine stable-face flip should remain an evaluated hard subset, not the entire orientation benchmark.

**Goal rules, enforced for every scored component:**

1. Orientation: sample stable object poses on the table (support footprint and center-of-mass projection inside the support polygon with positive tolerance; verify settling under physics on a clean table). Reject physically fragile upright standing poses for elongated objects, e.g. cereal boxes standing on their narrow bottom face with the **longest dimension vertical**. Use quantitative geometry/stability screening (aspect ratio, support margin, gravity stability) and report thresholds. Do not filter out ordinary challenging but stable reorientations. For an orientation-scored task, require **SO(3) geodesic rotation distance >=60°** from the start. The success tolerance remains **<=30°** unless a separately declared protocol justifies changing it. Sample many angles and rotation axes; ensure goal orientation is not initially inside the success set.
2. Position: sample target COM projections on the **actual tabletop free-space region**, with object-size-aware footprint, scene-boundary and fixture clearances. Require initial-to-goal planar displacement **>=6 cm**, and a target success region of **radius 3 cm** (not the old 5 cm). Sample multiple displacement bands/directions. No goal may be under, inside, behind an unavoidable collision, or geometrically occluded by a fixture. Ensure both the target object's full footprint and a usable placement approach corridor clear the fixture by a configurable safety margin (start with >=2 cm surface clearance, plus geometry/uncertainty allowance; report exact rule). Do not put goals outside the robot/object reachable workspace.
3. Reposition: score **3 cm position radius only**; orientation is unscored but the achieved pose must be stable. Reorientation: score **30° rotation only**; position may move provided the object stays safely supported in workspace. Repose: simultaneously require **rotation >=60° start-to-goal, displacement >=6 cm, success <=30° / <=3 cm**, with final physical stability. For every task, a goal must be outside the starting tolerance.
4. **Stable vs reachable:** geometric feasibility and a collision-free placement/approach are necessary, *not proof of dynamic reachability*. Implement a deterministic rejection-sampling `goal_validity` tool plus simulator stability-settle check; visually audit challenging cases before freezing. Use training/development feasibility pilots or an independent predeclared reachability screen, never choose official goals because the proposed controller or simulator oracle happens to succeed on them. Log rejection reasons/rates, source/goal distances, support margins, and avoid biased easy-only filtering.
5. Keep safety limit comparable to 2.10 (45 N retreat/reflex, 80 N stop unless code verifies otherwise). Success requires supported, near-rest state for **3 consecutive control ticks** after actual interaction; default existing velocity tolerances ~2 cm/s linear and ~0.3 rad/s angular, subject to verified repository convention. **Early terminate immediately upon validated success**; never continue to 600 ticks for successes. Log actual ticks and wall-clock cost. Do not count an invalid goal as failed controller execution; report *all* invalid goals and denominators separately.
6. Seed, freeze, and share the same start pose, random goal, target, tool, fixture, physics conditions and initial validity for paired controllers. Derive invalid-start eligibility **independently of which controller runs**, to avoid Phase 2.10's controller-dependent denominator drift. No sampling goals post hoc to favor one arm.

### 2.3 Official matrices, WM prediction and MPC rollout (both ID and OOD)

Reproduce the **Phase 2.10 evaluation categories** on the revised benchmark: three task families, object × tool × fixture held-out axes, combined OOD, paired success differences/CIs, per-goal-angle/difficulty and contact mode, with/without-fixture utility, proposal coverage and ranking regret, force/safety rates, failure taxonomy, task ticks and 2.10 legacy benchmark regression where genuinely comparable.

**New mandatory axis: held-out world-model prediction tests (ID and OOD)** alongside MPC rollouts, not only training error:

- Freeze a separate held-out trajectory pool before training: ID and OOD object/tool/fixture subgroups plus all combinations, with both **uniform** and **mode-balanced** (tip, slide, pivot, fixture contact, support change, impact, settle, no contact) panels. Training play and relabeled goals must not touch the official test trajectories.
- Evaluate **10/30/60-tick** free-running WM rollout errors and one-step errors: object rotation (SO(3) geodesic degrees), COM translation (cm), velocity, combined normalized error, median/p90 and calibration by ensemble. Evaluate contact-event precision/recall/F1, event onset timing and post-transition drift where labels are available. True future states for metric computation only, not model inference inputs.
- Report **ID vs OOD WM errors** separately for objects, effectors, fixtures, double/triple OOD; break down by task-relevant transitions and duration. If 60-tick outcomes truncate, report denominators and don't silently compare unequal horizons.
- MPC: success numerators/denominators, 95% paired/cluster bootstrap CIs, actual ticks to success, execution wall time, contact transitions, proposal oracle coverage (when separately available), value-ranking regret and safety events. Hold equal decision/physics budgets when comparing methods unless ablation explicitly changes them.
- Where feasible run **simulator-dynamics ranking/planning as a privileged diagnostic**, clearly non-deployable, to distinguish proposal coverage from WM ranking errors. A one-step oracle coverage is *not* a strict upper bound on multi-stage success.

**80% targets:** >=80% macro-aggregated ID and >=80% macro-aggregated OOD MPC SR separately, with numerators, denominators, uncertainty and per-task breakdowns. If misses, identify which interaction modes prevent 80%; do not claim an overall success solely because reposition dominates.

## 3. FIRST: early ablations, publish results before large-scale experiments

### 3.1 MPC scored proposal count: 24 → 48 → 96 → 192

Ablate **K = {24, 48, 96, 192} expensive WM-evaluated proposals per MPC decision** early, with identical generator, world model, horizon, execution and paired seeds. Separate the size of the **cheap initial candidate pool** (e.g. 256) from K. Preserve feasibility checks, candidate diversity, contact-mode mix, wall-time and evaluation protocol; track effective unique/feasible proposals, not just nominal K.

On a reasonably sized **paired ID + OOD development panel covering all three task families** (prioritize hard reorientation/repose and fixture scenes), report immediately:

- Full-task SR vs K, including ID/OOD and 0/1 fixture.
- Candidate coverage (fraction containing at least one feasible useful contact or intermediate-effect progress candidate), simulator-shadow best candidate where affordable, top-1 regret, success per model call and per wall-clock second.
- Compute/latency per decision and rollouts/ticks per trial; WM exploitation/uncertainty and proposal saturation.
- Both **fixed compute** and **fixed K** comparisons for any new value-guided pre-ranker; otherwise gains might reflect simply doing more search.

If 192 does not help or exceeds compute, adopt a smaller K with a recorded reason, rather than assuming more is better.

### 3.2 Rollout time limit: 300 → 800 ticks; default 600

Run **300, 400, 600, 800-tick** full-episode cap ablation, as early as possible, with **success-based early termination** (3-tick settled hold), identical starts, goals, safety and controls. At least one core baseline and one promising variant if available. Do this on both ID and OOD and report separately for reorientation/reposition/repose, success-vs-ticks, median/p90 completion ticks, failure timeout fraction, physics calls and compute time.

- **Default large-scale cap = 600 ticks**, unless user changes it after seeing early report; publish interim findings **within the first ~4 hours** to a prominent `EARLY_ABLATIONS_210B.md` and the artifact status page. Include 300-vs-400-vs-600-vs-800 exact SR/denominators and cost. 800 is a ceiling tested, not the default.
- Time is **simulation control ticks**, not wall-clock evaluation time. Keep per-decision MPC prediction horizon separate from total episode tick cap.
- A longer cap must not hide excessively slow or unsafe behavior; include success-at-300, success-at-600, area-under-success-vs-tick curves and safety stop rate.
- Do **not** run the full 4×4 product of K × episode cap unless cheap; use separate controlled sweeps and a small confirmatory cross-check on selected K/ticks combinations.

## 4. H1 — Physically grounded cross-effector contact-effect transfer for efficient play

### 4.1 Transfer *interaction physics*, not raw tool trajectories

Construct a source atlas from existing **goal-free** play across training effectors. Source event record:

\[
\mathcal E=(c_{\mathrm{obj}},n_{\mathrm{obj}},\mathcal G_{\mathrm{local}},m_{\mathrm{before}},u_{\mathrm{relative}},\Delta x_{\mathrm{obj}},m_{\mathrm{after}},\sigma,\text{provenance}).
\]

Where records include object-frame contact point and normal, local effector/object surface geometry, fixture/support contact graph, relative motion / estimated wrench, resulting SE(3) object motion and support/contact transition, uncertainty, event frequency and source provenance. Prefer mechanically meaningful modes: `free`, `single-object-contact`, `table-slide`, `fixture-braced`, `pivot-established`, `support-transition`, `topple`, `release-recontact`, `settle`; overlapping multi-label modes are permitted. **No hand-coded "flip a cereal box" or named-tool action script.** Simulator impulses may generate training labels; deployed play selection uses inferable geometry/kinematics/state.

When B is new, retrieve source effects with matching target/fixture/contact *geometry and mode*, then **remap** canonical interaction geometry to B's reachable contact patch/motion. Reject unachievable wrench cone, IK reach, collisions, insufficient clearance, excessive predicted force. Start with transparent nearest-neighbor matching and geometric contact optimization; add learned metric only if held-out precision improves. Source records should offer **effect hypotheses** and exploration subgoals, not fixed executed trajectories.

### 4.2 Use evidence from B to choose play

Define the candidate exploration score, subject to hard feasibility/safety:

\[
S_B(a)=\alpha\,\widehat{IG}_{\rm WM}(a)
 +\beta\,N_{\rm effect/mode}(a)
 +\gamma\,T_{A\to B}(a)
 -\delta\,R_{\rm safety}(a).
\]

- `IG`: preferably estimated **reducible epistemic uncertainty** / expected model improvement, not raw ensemble disagreement alone.
- `N`: rare/undercovered **achievable contact-effect bins and mode transitions**, especially wall-assisted pivot, stable toppling and multi-contact settling; not 100 copies of identical failure.
- `T`: calibrated chance that the transferred source effect can be realized with B. Audit false-positive transfer and **negative transfer** (A feasible/B not feasible).
- `R`: predicted collision/force/unsafe execution cost. All unsafe actions rejected, not merely downweighted.

Use batch diversity/contact-mode quotas and a nonzero exploration fraction so B can discover new mechanisms absent from A's archive. Update atlas with successes, failures, uncertainty and B-specific geometry rather than recording only successes.

**Important: collect data only to fill diagnosed mode gaps.** Do not default to collecting millions of extra ticks. Before each additional collection, identify which events/dynamics are underrepresented and which downstream failure depends on them.

### 4.3 Critical controlled transfer experiment

Select **at least 2 new-to-base-model B effectors from the 15-training-tool pool** for early controlled adaptation (leave-B-out source WM/atlas). Expand to >=4 B effectors and >=2–3 collection seeds if feasible. Evaluate at **0 / 2k / 5k / 10k / 25k / 50k** actual B interaction ticks (scale budgets only with measured throughput). All arms share identical base checkpoints, B tools, target/fixture distributions, adaptation updates, optimization steps per data volume, seeds where possible and fixed validation/test panels:

| Arm | Play method | Required comparison |
|---|---|---|
| P0 | uniform feasible contact play | strong simple baseline |
| P1 | WM disagreement play | uncertainty-based baseline |
| P2 | disagreement + effect/contact-transition novelty | earlier coverage baseline |
| P3 | **exact old Phase 2.10 cross-tool library mechanism** | falsify claimed novelty vs existing method |
| P4 | **new geometry-aware contact-effect transfer** | **H1 primary method** |
| P5 (if budget) | P4 without contact-mode matching, with shuffled/mismatched atlas, or with direct action copy | causal check for useful transfer |

Mandatory measurements by B-play budget: **WM ID/OOD error** (uniform and mode-balanced), rare event/onset errors, downstream **same-controller MPC SR**, contact-mode/effect-bin coverage, useful successful mode-transition rate, safety events, transfer realization precision, interactions-to-matched-SR, curve AUC and compute. If no arm reaches chosen threshold, report censored threshold and AUC; do not fabricate sample-efficiency ratios. Count all simulator physics steps including reset-to-state counterfactual branches, and separately report sequential real-world-compatible cost.

An illustrative sample-efficiency metric is:
\[
E(\tau)=1-\frac{N_{\rm transfer}(\tau)}{N_{\rm uniform}(\tau)}
\]
for reaching the same held-out success threshold \(\tau\). **Demonstrate uncertainty across seeds; higher effect bins alone does not validate H1.**

Test source-atlas scaling with **1/2/4/8/14** source tools if affordable, keeping B fixed, to see whether diverse knowledge increasingly improves B's early learning curve. Strictly OOD five-tool zero-shot evaluation uses **no B training data**; optional five-tool few-shot adaptation reported separately as `adapted OOD` and is never folded into zero-shot OOD.

## 5. H2 — Goal-conditioned V/Q from play, used in TWO distinct places

### 5.1 Hindsight goal relabeling from goal-free play

Start with all eligible goal-free trajectories from training objects/tools/fixtures. For each sequence:

1. Sample trajectory state \(s_t\), including target and tool rigid state and available contact/support/fixture geometry.
2. Sample a **future achieved, preferably stable** target-object configuration \(g=s^{obj}_{t+k}\), over multiple \(k\) scales, including across contact-mode transitions. Use masked goal \(g=(M_p,p_g,M_R,R_g)\) to cover position-only, orientation-only and joint goals. A future achieved pose is a positive training goal; a physically unstable transient pose should not be treated as a valid terminal manipulation goal.
3. Relabel intervening state-action transitions as examples of reaching that goal; include time-to-goal/discount, terminal settle indicators and contact-mode sequence. Keep trajectory temporal ordering and primitive boundaries.
4. Train **goal-conditioned V(s,g,e,o,f)** for discounted reachability / success within horizon, or **Q(s,a,g,e,o,f)** for action-conditional reachability. Begin with conservative supervised multi-horizon reachability/temporal-distance prediction; consider goal-conditioned offline TD/Q only if stable and properly regularized.

\[
V_\phi(s,g,e,o,f)\approx P(\text{reach and settle within }H\mid s,g,e,o,f)
\]

`e`, `o`, `f` must be **geometry/contact-conditioned**, not mere tool/object instance IDs: held effector surface points and relative TCP, target shape/pose/twist, 0/1 fixture shape/pose, support/contact context, jaw/kinematic feasibility. **Same object pose does not imply same reachability** when support or fixture contacts differ. Ensure a sensible no-fixture input. Account for SO(3) symmetries or explicitly report ambiguous equivalent stable poses; use quaternion/rotation-matrix representations, not discontinuous naive Euler regression.

**Offline learning caveat:** hindsight relabeling gives positives along observed actions; it does **not** establish that arbitrary unseen actions are failures, nor guarantee good value estimates out of support. Calibrate, apply conservative OOD/action penalties or ensemble uncertainty, use held-out trajectory goals, and compare against a simple geometric distance-to-goal score. Add negative/distractor goals carefully (clear physically disjoint or demonstrably unachieved within horizon) without assuming absence in data equals impossibility. Avoid value learning that just approximates Euclidean/SO(3) goal distance.

### 5.2 Use V to guide **efficient play** (explicit H2-play ablation)

Value is a **reachability frontier**, not an instruction to always pick the easiest/highest-V goal. Sample effect goals from atlas/future-achieved-goal distribution across varied contact-mode transitions; prioritize goals where value is intermediate/uncertain, skill progress is measurable, coverage is low, and a safe experiment is feasible. Select contact actions via geometry-conditioned proposal generation and V/WM predictions, with exploration entropy and mode diversity. If high-V only produces familiar sliding, change curriculum toward reachable but not mastered transitions.

Ablate **same source atlas / same B interaction budget**:

- `H2-play-off`: mode/uncertainty/transfer-guided play without learned V.
- `H2-play-on`: identical play + goal-conditioned V-guided effect goal selection/action exploration.
- `H2-play-geometry`: replace learned V with pose-distance or scripted heuristic of equal budget (important simple baseline).

Evaluate learning curves on **fixed** downstream WM and MPC validation procedures. Do not confuse improvement in B sample collection with improvement from enabling V inside MPC.

### 5.3 Use V/Q for **MPC action proposal**, not only terminal reward (H2-MPC primary ablation)

**Candidate generation/pre-ranking (mandatory):**

1. From the current state, tool, target and fixture, generate **Ncheap >= 256** diverse feasible raw contact candidates using geometric priors, effect-atlas retrieval, fixture-affordance proposals and (if supported) multi-stage contact sequences. They must be legal 7D actions/primitives under the current controller; do not invent a physically impossible action generator.
2. Score each cheaply by **(a)** an action-conditioned Q, \(Q_\psi(s,a,g,e,o,f)\), **or (b)** a short WM/OM estimate \(\hat s'\) followed by \(V_\phi(\hat s',g,e,o,f)\). **A state-value V alone cannot rank actions without an action-dependent predicted successor.** Apply uncertainty/OOD and force/feasibility penalties.
3. Retain top **K = 24/48/96/192** with **diversity and contact-mode quotas** (not only highest-value duplicates). Compare with the same K selected by previous twist/geometry heuristics and with random feasible proposals. Feed exactly those K to the unchanged costly WM rollout/MPC. Report cheap-ranking overhead, total latency and fixed-compute comparisons.
4. Optionally use V at the **MPC rollout horizon**:

\[
J(A)=\sum_{h=0}^{H-1}\gamma^h r(s_h,a_h,g)
+\lambda\gamma^H V_\phi(\hat s_H,g,e,o,f)
-\beta U_{\rm WM}(A)-\eta C_{\rm force/collision}(A).
\]

Separate tests of **pre-ranking**, **terminal value** and both. Do not blindly trust high V when model rollouts approach unknown contacts; calibrate and verify proposal rank with simulator-shadow executed outcomes on dev states.

**Required H2-MPC variants, same pretrained WM, same play data, same goals:**

| Name | Proposal selector | Terminal V | Purpose |
|---|---|---|---|
| M0 | original 2.10 geometry/twist heuristic | off | original-style baseline on new benchmark |
| M1 | larger K, original heuristic | off | separate search budget effect |
| M2 | geometry/goal-distance pre-rank | off | cheap score baseline |
| M3 | **learned Q or 1-step WM+V pre-rank** | off | value-guided proposals |
| M4 | original heuristic | **on** | terminal V only |
| M5 | **learned pre-rank** | **on** | combined |
| M6 (optional) | value + contact-mode multi-stage proposals | on/off ablation | longer-horizon reachability |

Primary outcome: **candidate coverage, oracle-best-in-set when measured, top-1 regret, real closed-loop MPC SR (ID/OOD), actual completion ticks, contact transitions, force/safety, and compute**. A better V calibration curve without better proposals or SR is insufficient. Test V on held-out object/tool/fixture combinations and compare finite-horizon success probability calibration by contact mode and difficulty.

### 5.4 Minimal factorial test to disentangle contributions

On identical dev scenes compare a **2×2**:

- Transfer-guided play OFF/ON (matched B data budgets, same final training protocol).
- Value-guided MPC OFF/ON (same controller architecture / compute; freeze model for each comparison).

If resources permit add the third factor **value-guided play OFF/ON**. Explicitly separate which data a V was trained on so changing exploration data is not confounded with changing value networks. Report the interaction effect: does the combination help beyond adding two independent gains?

## 6. Contact-mode-aware multi-stage MPC and fixture utility

### 6.1 Multi-stage contact planning

Allow the planner to predict and select **useful intermediate contact/support states** instead of scoring only the endpoint error after one push. Candidate transitions can include `object-wall support`, `pivot establishment`, `release-recontact`, `stable support-face transition`, `settle`. Discover these from interaction data and geometry, **not** task-specific hard-coded flipping scripts.

Implement the cheapest credible extension first: short two-stage primitives / a small effect-graph search / limited beam search using current WM, OM, atlas and optionally V. Both stages must be executable by the existing 7D controller; replan after contact-mode events. Only expand to longer search if it improves **candidate coverage and full-task SR** under a measured compute budget. Stage selection must be compatible with unknown held tools and random stable pose goals.

Mandatory measurements: one-stage and multi-stage candidate coverage, **full-task ID/OOD SR**, median/p90 ticks, number and types of contact transitions, mode-prediction precision and excess planner calls. A first-step move that does not immediately reduce goal error may still be valuable if it establishes a useful pivot; test this explicitly.

### 6.2 Fixture-affordance proposals rather than collision-only avoidance

For **0 or 1** varied fixtures, derive proposed useful constraints automatically from fixture geometry, e.g. accessible contact surfaces, contact normals, approximate reaction wrench cone, prospective support/pivot region, feasible escape/rotation path, approach clearance. Propose intermediate **object-fixture** contacts where they could facilitate the required rotation or combined pose; the tool and object must not interpenetrate the fixture. Distinguish **intended contact by target object** from forbidden collisions by held tool/robot.

**Fixture research is an unproven hypothesis.** Compare **same start and same physically valid goal** with fixture vs fixture removed, using paired matched rollouts, for hard flip, arbitrary large rotation (including ~180° yaw), and repose subgroups. Report:

- `helped`: success with fixture, failure without; `hindered`: opposite; confidence intervals; net fixture utility and mode-conditioned effects.
- Fraction of trials where object-fixture contact actually occurred and contributed to progress, useful pivot establishment, and success after fixture-assisted contact.
- With-fixture learned proposals vs collision-avoid-only proposals, plus no-fixture controls.

Avoid cherry-picked setups or claiming positive benefit from a visually attractive but failed contact. If fixtures continue to obstruct, say so and explain whether the failure comes from candidate generation, infeasibility, contact modeling or too-short execution.

## 7. Controller selection, baselines and trustworthy statistics

Re-run the **frozen Phase 2.10 controller** with the **new random-goal, 0/1-fixture, 3-cm position, 600-tick** protocol as the historical controller baseline (adjust only the goal interface and the identical new termination/evaluation rules). Also include an ablation with the original 300-tick cap if feasible. Do not put old 60.6% beside new SR without an explicit `not comparable` warning.

Use immutable manifests and splits, matched seeds, fixed validation panels, and checkpoint hashes. Development can be iterative; keep a final **untouched** evaluation manifest that cannot influence training, model selection, hyperparameters, goal thresholds or debugging. A reasonable official design is **2 object statuses × 2 tool statuses × 3 fixture statuses (none / 1 ID / 1 OOD) × 3 families = 36 cells**, with **>=30 predeclared attempts per cell when throughput permits**, and balanced independent goals. Explicitly report the exact sampled counts/invalid cases and ensure new effort's 15/5 split is represented. Reserve both hard and easy stable goals. Any newly discovered official test weakness is reported as a result, not used for post-hoc controller changes.

Ablation priority under 20h:

1. Early **K=24/48/96/192**, **episode cap=300/400/600/800**.
2. Clean H1 comparison **uniform vs old-library transfer vs geometry-aware new transfer** at multiple B budgets; include uncertainty+novelty if possible.
3. Clean H2 comparison **geometry ranker vs learned V/Q proposal ranker** and **terminal V-only**.
4. Combined H1+H2, multi-stage contact planning and fixture-affordance proposals.
5. Broader scaling / architecture variants only if previous gates succeed and time remains.

Report bootstrap confidence intervals, paired success counts (`ours-only`, `baseline-only`), mean and variance over exploration seeds, and calibrated risk. Compare **compute-matched** variants, and identify whether a failure arises from proposal generation, proposal ranking, dynamics prediction, goal reachability or execution timeout. No post-hoc cherry-picking of better seeds.

## 8. Mandatory video and artifact standards — **update repository CLAUDE.md**

**Before generating any phase artifact, APPEND the reusable section below to the repository's existing `CLAUDE.md`** (merge without deleting older instructions; check for existing similar sections and deduplicate). This is a cross-project presentation rule, not just a one-off 2.10b modification. Also implement its behavior in the actual rendering pipeline; editing the text file alone is not sufficient.

### `CLAUDE.md` section to append verbatim or improve conservatively

```markdown
## Artifact video rules: physically grounded goals, synchronized comparisons, readable contact dynamics

- Render **goal position markers natively inside ManiSkill's scene**, not as post-hoc 2D dots. The position dot must lie on/slightly above the tabletop at the goal location, with depth testing, correct occlusion, and a camera/view configuration that **never draws the marker over the target object, held tool, or fixture**. It may overlay only free tabletop/background. If the goal lies under the object at completion, the scene must naturally hide the dot behind the object. Validate via screenshots at start, mid-run, and success/failure; revise marker geometry/render layers if necessary.
- Show the **goal-object outline/ghost at the full desired SE(3) configuration** (especially repose). Use a legible semi-transparent or wireframe ghost with proper depth handling, and avoid obscuring live objects or contacts. Position marker and orientation ghost must agree numerically with the manifest goal.
- EVERY overview/paired/comparison video must display **current orientation and goal orientation in a right-hand sidebar outside the simulation viewport**, plus current/goal planar position and remaining errors where relevant. Use unambiguous quaternion/rotation-matrix or axis-angle/annotated yaw-tilt conventions; do not report misleading raw Euler differences as SO(3) error. In the artifact section **"Ours and the baseline on the same trials"**, make the right sidebar mandatory for **all** videos, not just the overview gallery.
- Produce two styles for each chosen episode: **clean** (no force annotations; goal ghost/marker + unobtrusive right sidebar retained) and **contact-annotated** (visible, distinct force readouts for **held-tool ↔ target-object** and **fixture ↔ target-object**, using simulator force/impulse-derived magnitudes clearly labeled as *simulated*, plus relevant contact points/normals or a contact timeline). For 0-fixture cases, fixture force is explicitly `N/A`. Do not confuse tool/fixture contacts or invent physical sensors.
- For a multi-panel mosaic, synchronize **simulation time across every panel** from the same start to a shared end time (max episode duration under that mosaic's predeclared cap). If a panel succeeds early, **freeze its last success frame** until the longest panel finishes; do not loop, accelerate or cut it. At the common end, insert an **identical synchronized white blank separator** (e.g. 0.4 s) across every panel before the next episode. Clean and annotated versions of the same trial must have identical source rollouts, timing and outcomes.
- Render all videos at **0.6× normal playback speed** (slow down, not speed up), with original simulation time and true playback-time annotations clearly distinguished. Avoid overly dense textual overlays; provide legends and readable contact-force units (N).
- Display success/failure, task family, target/tool ID/OOD status, fixture category, goal type and experiment seed in unobtrusive sidebar/caption. Every reported video must correspond to logged, counted episodes; if rendering from a re-simulation, verify it matches the original recorded outcome. Never present manually staged successes as evaluation rollouts.
- Provide a **2×3 qualitative overview**: columns = reorientation / reposition / repose; top row = clean; bottom row = contact annotated. Include paired baseline-vs-ours examples, honest failure cases, fixture-assisted examples only when actually observed, and a separate experiment showing intended vs realized contact-mode transitions. Videos must include a shared synchronized freeze/white separator rule.
- Run an automatic + visual video QA gate: marker depth/occlusion, ghost alignment, sidebar for every video, both force channels, consistent temporal alignment, 0.6× playback, white separators, complete final success frame. Fail the artifact build loudly on a missing required field; do not silently omit or fake a graphic.
```

### New Phase 2.10b artifact (new URL/page, not overwrite Phase 2.10)

Build a **new** artifact from reproducible local scripts/results; update status approximately every 30 minutes where infrastructure supports it. Make the first screen understandable to a researcher who knows nothing about your phase labels:

1. **Research question and 2 contributions** with a clear pipeline diagram: source play -> contact-effect atlas -> B-efficient play -> shared WM; separately play-derived goal-conditioned V -> V-guided play and MPC proposal ranking -> full MPC.
2. **Live empirical verdict**, explicitly `preliminary` vs `frozen official`, 80% ID/OOD targets and exact numerator/denominator, all three task families and held-out axes. Never mix old benchmark scores with the new random-goal benchmark as if directly comparable.
3. **Early ablation dashboards**: scored K 24/48/96/192 and execution cap 300/400/600/800 (ID/OOD SR, compute, ticks); publish early rather than hiding until final report.
4. **H1 plot**: B-play-budget learning curves (0–50k+) for uniform / old transfer / geometry-aware new transfer, mode-balanced WM error and downstream MPC SR, uncertainty and safety rates. Declare whether transfer actually improves sample efficiency.
5. **H2 plot**: V/Q calibration and held-out reachability (including contact-mode transitions); compare original/geometry/value proposal rankings and terminal V ablation, coverage, compute-matched MPC SR.
6. **ID/OOD WM prediction** at 1/10/30/60 ticks and support-mode subgroups, plus **ID/OOD MPC SR** heatmap over object × effector × fixture and all task families.
7. **Fixture paired utility** (0 vs 1 fixture, same valid goals), including helped/hindered and targeted contact modes; may be negative.
8. **Video section** following `CLAUDE.md` rules; 2×3 overview, clean/annotated paired same-trial clips, **"Ours and the baseline on the same trials"** with right-hand current/goal orientation sidebar on *every* video, valuable fixture contacts, full failures, planner-at-work and WM predicted vs measured outcomes.
9. **Methods and reproducibility**: definitions, conditions, exact seeds, checkpoints, code/config hashes, all discarded variants/negative findings, run commands and raw numeric result links. Avoid obscure variant names without explanation.

## 9. 20-hour autonomous schedule and early user-facing decision points

Start timer on actual launch, write absolute start/deadline and track compute. These intervals are suggested; overlap lightweight evaluations and training when safe, but reserve a protected finish window.

| Elapsed time | Work and required output | Gate |
|---|---|---|
| **0:00–1:30** | Audit repository, existing 2.10 model and results, 15/5 tool inventory, 0/1 fixture availability; branch and no-overwrite checks; add video rules to `CLAUDE.md`; baseline smoke tests | No change until baseline works and split leakage checks pass |
| **1:30–3:30** | Implement stable random-goal sampler, 3-cm position rule, clearance/reachability check, fixed manifests; run **300/400/600/800** and **K=24/48/96/192** paired pilot studies on both ID/OOD; render marker/ghost/sidebar smoke video | **Immediately publish early tick-cap and K results**; large eval defaults to 600 until user chooses otherwise |
| **3:30–7:30** | Build geometry-aware contact-effect atlas, remapping, mode labeling/quality audit, controlled B-efficient-play arms and checkpointed first adaptation curves | Gate H1 on useful rare-contact events, fixed-panel WM error, early downstream SR; stop blind extra play |
| **7:30–11:30** | Build and calibrate hindsight-relabeled V/Q; **V-guided play** and **V/Q proposal pre-ranking** separately; cheap top-256 screening vs K full WM rollouts; early matched MPC dev checks | Gate H2 on calibration, proposal coverage and useful closed-loop movement, not only loss |
| **11:30–14:30** | Integrate promising H1 + H2; short contact-mode multi-stage planning and fixture-affordance proposals where justified; paired 0/1 fixture analysis; dev ablation matrix and failure analysis | Retain only supported improvements; use separate validation set to select controller |
| **14:30–17:30** | Freeze best defensible controller, data, goals, split and scoring; evaluate **official ID/OOD WM prediction + MPC**, old 2.10 rerun on new benchmark and optional legacy comparable regression | No test-driven refitting after freeze; report both targets honestly |
| **17:30–20:00** | Generate artifact, all plots/videos, verify synchronized 0.6× clips and markers, bootstrap CIs, all files, negative findings, reproducibility/resume commands, final handoff | A smaller complete, audited study beats an unfinished expanded experiment |

**Important:** If the early K/tick ablation is delayed by infrastructure, preserve the **600-tick default**, present precise interim results as soon as they exist, and log why the requested early gate could not finish. Never claim it completed if it did not. Avoid any tool- or task-specific hand-authored shortcut just to chase 80% SR.

**Self-improvement loop, every 30–60 min:** `measure bottleneck -> propose falsifiable change -> execute minimum paired test -> inspect contact sequences and metrics -> accept/revert -> record -> next test`. Keep stable checkpoints; monitor GPU/CPU memory; avoid overlapping heavy render and training jobs if resources conflict. Use restartable, idempotent manifests and scripts. If a hypothesis fails, record the negative result and focus on the next high-value hypothesis. No idle overnight periods.

## 10. Files, tests and final handoff (must exist)

```text
CLAUDE.md                                      # append reusable video/goal presentation rules
PHASE_2_10B_CLAUDE.md                         # copy these instructions to repo
PLAN_210B.md                                   # live plan + 20h budget / gating
EARLY_ABLATIONS_210B.md                        # <=~4h early K and 300..800 tick results
SPLITS_210B.json                              # 15 train / 5 held-out tools, 21/15 targets, 0/1 fixtures
GOAL_MANIFEST_210B.json                       # frozen valid random stable goal pool; filters + hashes
FROZEN_210B.json                              # frozen official controller and metric definitions
PHASE_2_10B_RESULTS.md                        # truthful 2-min verdict, full metrics, ID/OOD, failures
PHASE_2_10B_METHOD.md                         # paper-ready H1/H2 methods, WM/OM/V/MPC input-output
PHASE_2_10B_FAILURES.md                       # failure mechanisms, contact mode and goal geometry
PHASE_2_10B_HANDOFF.md                        # re-run/resume/eval/render commands and next steps
DECISIONS_210B.md / RUN_LOG_210B.md           # paired hypotheses and timed actions
results/oplay210b/                            # immutable play, checkpoint, metrics, videos, plots
scripts/v210b/                                # deterministic pipelines; no manual figure data
```

### Mandatory acceptance tests

- [ ] `15 train / 5 held-out tools`, train/test object split and 0/1 fixtures verified; no data/split leakage.
- [ ] Three task families use **random stable reachable-in-geometry goals**, rotation >=60° where scored, position >=6 cm where scored, success 30°/3 cm; no upright elongated boxes or goals behind/inside fixtures.
- [ ] Goal visibility QA: ManiSkill native table-level goal marker never occludes live objects; ghost pose accurately rendered; right sidebar for **all** video types.
- [ ] Early ID/OOD `K={24,48,96,192}` and `T={300,400,600,800}` reported with honest compute and counts; large-scale default 600, early success stop.
- [ ] H1 matched-budget learning curves show old library versus new geometry-aware transfer and uniform; at least two B effectors or explicit why not.
- [ ] H2 play-guidance and MPC proposal-guidance tested **separately** against non-learned value/pose-distance controls; V and Q correctly conditioned on geometry/contact.
- [ ] Proposal coverage, top-1 regret, full SR, actual ticks/contact transitions and force/safety reported; multi-stage/fixture utility tested rather than asserted.
- [ ] WM prediction **ID and OOD** at multiple horizons and event-conditioned; **MPC ID and OOD** for all families and held-out axes; CIs and denominators.
- [ ] New artifact with **0.6× synced panels, freeze successful episodes, simultaneous white separators, clean & force-annotated versions, separate tool-target vs fixture-target forces**, accurate goal orientation sidebar in baseline comparisons.
- [ ] Results, negatives, official protocol, frozen checkpoints, raw records, and reproducibility documented within 20h.

## 11. Research inspirations (do not claim these papers already solve H1/H2)

- Chebotar et al., **Actionable Models: Unsupervised Offline Reinforcement Learning of Robotic Skills**, ICML 2021, goal-conditioned Q-learning with hindsight relabeling and offline conservatism: https://proceedings.mlr.press/v139/chebotar21a.html
- Park, Kreiman, Levine, **Foundation Policies with Hilbert Representations**, ICML 2024, temporal-structure-aware representation and goal-conditioned control: https://proceedings.mlr.press/v235/park24g.html
- Sancaktar, Blaes, Martius, **Curious Exploration via Structured World Models Yields Zero-Shot Object Manipulation**, NeurIPS 2022, structured model-based intrinsic exploration: https://arxiv.org/abs/2206.11403
- Hafner et al., **Plan2Explore**, model-disagreement-driven exploration: https://arxiv.org/abs/2005.05960
- Contrast against the project's own *Phase 2.10 H1 negative experiment*, not only external SOTA. Distinguish contact-effect transfer for efficient new-effector play from ordinary cross-embodiment shared-model training, and distinguish V-guided **proposal generation** from merely adding a terminal goal-distance reward.

---

**Final research verdict must answer directly (including if the answer is NO):**

1. **H1:** Does source-effector contact-effect transfer reduce new-effector B interaction cost at equal WM initialization, training compute and held-out task SR? What is the improvement, seed uncertainty, evidence of *real* mechanical transfer and negative transfer?
2. **H2:** Does a play-trained goal-conditioned reachability/value model improve **play efficiency**? Separately, does it improve **MPC candidate action coverage, ranking and closed-loop ID/OOD SR**, above geometry/twist and larger-proposal baselines at equal compute?
3. **Planning:** Do 24/48/96/192 candidates, 300/400/600/800 episode caps, contact-mode multi-stage planning or fixture-affordance proposals improve completion, and what are the costs?
4. **Generalization:** Are WM prediction and MPC rollout genuinely better on held-out object/tool/fixture axes, including three-task family and joint OOD? Are **ID >=80% and OOD >=80%** met? Which failures remain?
5. **Fixture utility:** Can a *single* passive fixture actually help on matched valid goals, and is the improvement causally associated with intentional object-fixture contacts rather than removing obstructions?

**Success requires reproducible evidence, not a polished web page or a target percentage alone.**
