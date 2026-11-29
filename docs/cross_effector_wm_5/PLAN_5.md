# Phase 5 — Fast falsification of diffusion world models for tool-assisted manipulation

Status: high-level research plan; experiments have not been launched by this document.
Created: 2026-11-24.
Primary question: can a prediction-only Diffusion Transformer (DiT) learn useful contact dynamics and improve MPC compared with an ensemble MLP, first in two separate fixed configurations and then across configurations and categories?

## 1. Research objective and scope

The long-term objective is a large-scale, task-agnostic play-trained world model for contact-rich manipulation with held everyday objects. The model should support goal-conditioned MPC with a specified tool and grasp, and eventually selection of tools, grasps and environmental arrangements. Phase 5 develops this capability through short experiments that isolate one uncertainty at a time.

The immediate priority is the DiT-versus-ensemble question. Begin with two independent systems: a screwdriver manipulating a long box, and the same screwdriver manipulating a blue hollow container. Train separate models for these systems. In each system, fix the tool, rigid attachment transform, object, low fixture and initial support state. Remove constant identity and geometry conditioning from both predictors. First establish whether DiT works in this restricted setting; then test whether it offers an advantage over a freshly trained, input-matched ensemble.

Expansion follows a deliberate sequence: dynamic states and starting support states, grasp poses, object identities, tool identities, fixture configurations, and finally learned geometry representations. The intermediate identity-conditioned system is explicitly an in-domain diagnostic. PointNet conditioning and unseen-category evaluation enter only after the identity-conditioned system works.

All numerical budgets and decision margins below are proposed experimental defaults, not historical findings. Register the final values before each comparison. A short run that has not learned enough to be assessed receives an **inconclusive** verdict, not a claim that diffusion cannot work.

## 2. Revised paper framing

### 2.1 Motivation and research question

Dexterous manipulation requires support, rotation, stabilization and constrained motion, but these effects can also arise through contacts between a held object, a target object and the environment. A parallel-jaw gripper can therefore use an everyday object as a temporary end-effector and use a tabletop, low fixture or table edge to constrain the target's motion.

The research question is: **can a dynamics model trained from demonstration-free interaction predict these contact transitions accurately enough to plan reorientation and repositioning across tools, grasps and target objects?** Phase 5 studies an ensemble MLP and a DiT as alternative predictors within a shared planning and execution pipeline. The architecture is an empirical choice until the experiments establish a difference.

The comparison with multifinger hands remains a motivation. A claim of comparable dexterity requires an actual matched multifinger-hand experiment; a bare-gripper baseline alone cannot support it. Avoid an unsupported claim that manipulation with an already held object is absent from previous work.

### 2.2 Three intended contributions and their required evidence

| Intended contribution | Evidence Phase 5 must produce |
|---|---|
| A benchmark for contact-rich manipulation with everyday objects and environmental supports | Matched held-tool/bare-gripper and support-route comparisons; verified collision geometry; measured reorientation, repositioning and repose outcomes. |
| A play-trained dynamics model for diverse contact transitions, comparing ensemble and diffusion predictors | Same-data, same-input prediction and action-ranking comparisons; controlled collection ablations; staged identity-to-geometry conditioning; later generalization tests. Name DiT as the main model only if its evidence warrants that choice. |
| Predictive planning for a given tool/grasp and for selecting tools, grasps and fixtures | Closed-loop improvement over the strongest reproducible controller and matched ensemble-MPC; configuration-selection regret and success; separately tested task-specific and general-purpose selection. |

### 2.3 Central hypothesis and sub-hypotheses

**Central hypothesis.** A model learned from physically diverse tool–object interactions can predict candidate consequences sufficiently well for MPC to achieve contact-rich manipulation across configurations, with generalization subsequently supplied by geometry conditioning.

1. **Contact capability:** held tools and environmental supports provide controllable routes for pivoting and support-state changes beyond a bare gripper under matched conditions.
2. **Predictive learning:** data that covers contact-transition boundaries supports accurate action-conditioned prediction and ranking. A DiT may represent multiple plausible outcomes better than an ensemble MLP; this advantage must be tested rather than assumed.
3. **Planning and selection:** improved candidate predictions translate into closed-loop task success and effective tool/grasp/fixture selection, including tasks requiring preparatory actions.

Task-agnostic means the dynamics predictor does not receive the terminal task goal or a task-success label. MPC supplies the goal-dependent cost. Category-general performance is a later empirical property, not a property established by ID conditioning. Demonstration-free collection may use scripted primitives; describe that prior explicitly.

## 3. Starting systems and asset decisions

### 3.1 Two separately trained tracks

| Track | Tool | Target | Initial restriction |
|---|---|---|---|
| B: long box | Default `ycb:043_phillips_screwdriver`, already present in the historical tool library | `036_wood_block`: the historical long box-like object, approximately 93 × 94 × 210 mm in the archived object manifest | One verified rigid grasp; one stable broad-side start; one fixed low step. |
| H: hollow container | The same screwdriver asset and the same rigid grasp transform | Likely intended asset: `Ecoforms_Plant_Container_QP_Turquoise`, the turquoise/blue open container in the historical dataset | One stable opening-up start, subject to physical verification; the same low step specification. |

Asset evidence: `docs/cross_object_2_8b/SPLIT_V3.json`, under `objects`, records the box dimensions and the container identity. Its old masses and support metadata are not automatically current physics settings. Resolve the corrected Phase 3.10 decomposition, mass/inertia and scale before use. Save an asset contact sheet to verify that the container matches the user's blue hollow object; do not silently substitute a solid cup or the unrelated YCB bowl. The box's archived ratio is approximately 1:1:2.26, consistent with the requested approximate 1:1:2 long box; do not substitute a thin pudding/cracker box or rescale the asset without a registered variant.

Use a low rectangular step, with a proposed starting height of 8 mm and a fixed pose. Later fixture heights remain within 0–10 mm; height zero denotes the no-fixture condition, not a degenerate collision shape. Evaluation contains at most one added fixture. The finite tabletop and table edge are always represented physically.

Choose the grasp once using handle accessibility, attachment validity and reachable working area. Store its full rigid transform, rather than an informal horizontal/vertical label. Use the same grasp for both tracks and both architectures. If the screwdriver cannot execute a requested insertion, record that limitation before considering a separately labeled grasp/tool variant.

### 3.2 What stays fixed and what varies

Initially fix identities, geometry, mass, friction, grasp transform, fixture pose and the initial support state. Allow a small, predeclared range of object planar position, yaw and tool approach states to create independent roots. Test friction or mass variation later as separate robustness experiments.

One initial support state does not mean every recorded state must remain on that support. A trajectory may pivot and settle on another face; its intermediate and terminal states are valid data. Stable reset roots initially originate from the fixed start family. Later reset experiments explicitly add reached intermediate states and physically validated constructed states.

For the hollow object, define support using contact patches, resting orientation and the opening axis. Do not infer a valid support face from a convex-hull face index alone. Audit symmetry: a geometrically symmetric yaw or 180-degree rotation is not automatically a distinct manipulation goal. Keep canonical pose error for diagnostics and separately define physically meaningful orientation goals and symmetry-aware scoring before evaluation.

## 4. Minimal pipeline and controlled model comparison

```text
Fixed root states + parameterized interaction primitives
    → recorded commands, physical states, contacts and reset ancestry
    → root-disjoint training / development / confirmation data
    → ensemble MLP and DiT trained separately on exactly the same data
    → common candidate predictions and same-start ranking tests
    → common feasibility checks, MPC cost and contact executor
    → measured closed-loop outcomes

After the fixed systems work:
    configuration IDs → larger in-domain configuration set
    → PointNet geometry latents → unseen instances/categories
```

### 4.1 Prediction contract

Start with `p(s[t+1:t+H] | s[t], history, A[t:t+H-1])`, where `A` is the commanded action sequence known when prediction begins. Use a short fixed horizon for wiring and a 40-control-tick horizon for the main contact comparison. Retain dense commands and timestamps; do not stretch an equal number of anchors across unequal primitive durations. Tune temporal stride only as a named experiment.

Inputs initially contain object pose and twist, tool/TCP pose and twist, current measured contact information, short history, action commands and time indices. Retain observable spatial quantities such as table height and relative position to the fixed step/edge when relevant. Removing geometry conditioning means removing point clouds, PointNet features, static shape descriptors and constant asset-ID tokens from the learned input; it does not mean removing the physical scene from the simulator or feasibility checker.

The ensemble and DiT must have the same available information. Audit inherited feature builders: masking an obvious point token is insufficient if pooled geometry or future-derived features remain in another input. The first comparison uses the same output variables and horizon. Predict object pose/twist first; contact-event outputs may be auxiliary. Do not require a large force/contact/TCP output vector before proving basic dynamics learning.

For rotations, use a valid representation with an audited decode and SO(3) error. Normalize using training data only. Record quaternion conventions, coordinate transforms and action units. Keep ended/lost flags and validity masks; padded terminal holds are not additional observed future dynamics. Long-horizon evaluation must not silently hold the last prediction beyond the model's trained horizon.

### 4.2 Models and baselines

| Name | Role |
|---|---|
| No-motion | Predict the current object pose at every future time; a sanity reference. |
| Fresh ensemble MLP | Primary architecture baseline trained from scratch on the same Phase 5 split, input fields and future targets. Count total parameters across members. |
| Prediction-only DiT | Denoise future physical-state tokens, conditioned on known state/history/actions. No action generation, configuration completion or terminal-goal input. |
| Deterministic Transformer | Conditional diagnostic to separate attention/sequence representation from diffusion when the principal comparison is ambiguous. |
| Historical ensemble/controller | Reproduction anchor with its original data and interfaces disclosed; not the same-data architecture control. |
| Simulator prediction/MPC | Privileged diagnostic using the same candidates, actuator behavior and executor. It is not an exhaustive physical upper bound. |

Use a direct fixed-horizon ensemble for the primary sequence comparison; also retain the established autoregressive tick ensemble as the historical-interface control. If only the autoregressive model is available initially, label the comparison as architecture-plus-factorization until the matched-horizon control is implemented.

Train small models first. Calibrate throughput and memory before fixing model sizes. Compare performance versus both training compute and examples processed; equal optimizer steps do not imply equal compute. Give the ensemble and DiT comparable tuning opportunities. At inference, report a common sample-count comparison and a common planning-latency comparison. DiT samples and ensemble members have different uncertainty interpretations; do not assume that their spread is interchangeable.

### 4.3 Feedback and action semantics

Offline prediction may condition on recorded commands only when those commands were available at the prediction origin. Commands generated later by feedback from the simulator's true future cannot be passed to the WM during deployable ranking.

First use fixed command segments with shared safety guards. Then test contact-closed primitives through one of two explicit contracts: (a) roll the controller and tick model together using predicted states, or (b) predict a primitive's physical trajectory/end state from its parameters and executor version. Label (b) as executor-conditioned dynamics. Train and evaluate that contract separately. Keep actual realized future tool motion, true future modes and forces as labels or privileged diagnostics, never hidden inference inputs.

### 4.4 Common MPC

Use a common proposal generator, candidate count, kinematic pre-filter, workspace/collision checks, rigid attachment and bounded navigation. Preserve orientation-first planning and post-tip refinement where those components apply, with identical settings across predictors. Record when a heuristic or fallback selects an action instead of the WM.

Score physical futures against a task goal outside the WM. For stochastic predictions, evaluate the cost of each sampled trajectory before aggregation; averaging incompatible rotations and then scoring can create a nonexistent intermediate outcome. Start with expected cost and shared validity penalties. Risk-sensitive scoring is a later ablation, with its validation-set calibration recorded. Do not rank by whichever generated sample happens to be closest to the true future or the target.

L2 is optional and gated later. Establish L1 prediction and MPC first. If added, L2 predicts primitive-conditioned physical states and contact transitions, not task-success probabilities.

## 5. Interaction families

| Primitive family | Physical sequence | Key failure to measure |
|---|---|---|
| Planar push | Acquire side contact, translate while keeping the support state, release and settle | No contact, uncontrolled yaw, unintended tip. |
| Planar yaw | Apply off-center push or tangential motion while preserving the support state | Translation without rotation, support loss. |
| Low-step pivot | Push the lower opposite edge against the step; apply a higher contact to rotate about the constrained support; release | Sliding along the step, jamming, loss of pivot. |
| Table pivot | Use suitable contact height/direction and friction to rotate about a tabletop support edge | Whole-object sliding, insufficient moment, return to the original support. |
| Table-edge lift/flip | Approach the edge, establish a controlled overhang, reach the exposed underside, lift/rotate, release onto a supported pose | Excess overhang, inaccessible underside, collision with the table, object loss. |
| Second tip / 180-degree transition | Settle or reacquire after the first rotation; establish the next support and execute a second rotation | First-tip success followed by unreachable or unstable continuation. |

Poke, scoop and lever motions are parameter variations or extensions where geometry permits them. A 180-degree flip may require two 90-degree transitions; do not assume a single primitive can complete it. For the hollow object, verify that the intended terminal pose is stable before imposing a 90-degree or 180-degree task.

Use contact feedback for acquisition, force regulation, pivot verification, progression by measured object rotation, support slip, contact loss and settling. Bound recovery attempts and navigation time across candidate switches. The tool remains rigidly attached; “slip” means tool–target or target–support slip, not tool-in-gripper motion.

For edge flipping, record overhang, signed COM/support margin, velocities and tool contact. A COM margin is a conservative guard, not a complete dynamic safety certificate. Include retreat or abort actions and measured loss rates. Fixture and edge collisions are checked against the full mounted tool and gripper, including below-table approach clearance.

Keep a bounded fraction of smooth random interactions and compositional primitive variations. A new behavior is a discovery candidate only after repeated physical execution; an unexpected transition is not automatically a new reusable skill.

## 6. Fast experiment protocol

### 6.1 Decision unit

Every numbered subphase records one primary question, one changed factor, frozen controls, data/checkpoint hashes, primary metric, smallest useful effect, sample budget and a decision. Outcomes are `supported`, `rejected within tested scope`, `inconclusive`, or `blocked by prerequisite`. Stop a completed subphase promptly and choose the next experiment from its failure signature.

A non-improvement after an oracle substitution does not by itself prove the replaced module is irrelevant: another module may mask its effect. Use conditional diagnostics, such as ranking only where a viable candidate exists, alongside full-suite reporting. Likewise, success rate is not the unqualified product of coverage, ranking and execution rates; those quantities depend on shared states and policies.

### 6.2 Proposed small budgets

- Wiring and replay: 8–16 roots, a few candidates per root, and a 32–64-trajectory training-overfit check.
- First real dataset per track: roughly 64 independent training roots × 8 sibling branches, giving about 512 primitive episodes. Collect both successes and failures; report actual counts rather than filling a quota with duplicate states.
- Development prediction/ranking: start with 32 independent root groups and up to 8 fixed candidates per group. Keep a separate confirmation set of similar initial size and open it only for a frozen comparison.
- MPC screen: 16 paired roots/goals per track, then 32–64 if the direction is useful. These are screening samples, not a universal power guarantee.
- Training: short resumable pulses, provisionally 5–15 minutes after throughput calibration. Inspect training fit, held-out curves and examples processed. Promote a promising pair of models to another bounded pulse; do not automatically launch an overnight sweep.
- Data growth: nested batches, approximately 512 → 1,024 → 2,048 episodes per track, only when a learning curve or a specific missing transition warrants it.

Freeze development stopping points before a comparison. Confirm promoted findings on untouched roots and additional training seeds, ordinarily three where practical. If a confidence interval cannot separate a useful improvement from a useful loss within the cap, report inconclusive. Prefer resolving an obvious implementation or coverage defect over running enough trials to detect a negligible difference.

Fast rejection is appropriate for NaNs, leakage, invalid rotations, inability to overfit a tiny deterministic subset, systematically wrong action sensitivity, or clear controlled inferiority after comparable optimization. Short undertraining cannot establish an architecture-wide negative conclusion. Distinguish **not competitive within the practical budget** from **not representationally capable**.

### 6.3 Metrics and proposed promotion rules

Report motion-conditioned and primitive-conditioned metrics separately for B and H. An overall average dominated by no-motion or planar motion is insufficient.

| Question | Primary measure | Supporting checks |
|---|---|---|
| Is useful motion predicted? | SO(3) geodesic error and position error on moving/support-changing segments, lower is better | Full-set error, twist error, support-state accuracy, physical validity. |
| Is a distribution predicted well? | A fixed sample-based distribution score, such as energy score using a declared normalized state distance | Outcome-frequency calibration, interval coverage, spread versus error; best-of-K only as diagnostic. |
| Can the model choose actions? | Same-root top-1 regret under a frozen goal cost, lower is better | Rank correlation, near-optimal selection rate, ties and repeatability. |
| Does MPC improve? | Sustained task success on paired roots/goals, higher is better | Object loss, errors, executed ticks, replans and wall-clock latency. |
| Is play useful? | Ranking/MPC improvement per simulation tick and per wall-clock budget | Transition coverage, repeatable routes, reset cost, rare-event frequency. |

For a root `r`, define regret as `J_sim(a_selected) - min_a J_sim(a)` over the same candidate pool and declared cost. Use repeated simulated outcomes on sensitive branches where affordable; distinguish single-realization regret from expected regret. Near ties should not be counted as catastrophic misrankings. Report averages and uncertainty across independent roots, not overlapping windows or siblings treated as independent observations.

Proposed decision margins for preregistration:

- **DiT works:** valid predictions improve on no-motion on relevant moving segments and on a random/geometric selector in same-root ranking; the corresponding MPC is useful on the covered task subset.
- **DiT is a promising replacement:** approximately 10% lower same-root regret than the fresh ensemble, with no material regression in motion prediction or object loss. This is a development promotion criterion, not a significance claim.
- **DiT improves control:** a predeclared practically useful paired success gain, provisionally 5 percentage points, confirmed with uncertainty and an inference-cost comparison. A tiny screen will usually be unable to establish this margin.
- **DiT does not outperform the ensemble:** retain the ensemble as the working reference and retain DiT as a measured research branch. Further scaling of DiT requires a concrete evidence-based experiment, not a desired paper conclusion.

A distributional advantage without ranking or control gain supports a distribution-modeling claim only. A single-object advantage does not establish cross-category superiority.

## 7. Subphase roadmap

The roadmap contains 56 small subphases. Each row is one experiment or one prerequisite audit, not a commitment to a long run. A successful component is versioned and protected by regression tests. Failed experimental additions can be omitted while the working pipeline advances. Branches marked diagnostic run only when the corresponding failure appears.

The first model comparison should start as soon as planar motion and one feasible pivot family have valid data. Completion of every edge-flip route is not a prerequisite for testing DiT.

### A. Establish trustworthy fixed systems

| ID | Single question / changed factor | Small decisive test | Decision and next step |
|---|---|---|---|
| 5.00 | Are the two intended assets and rigid screwdriver grasp correctly specified? | Inspect the long-box dimensions and a rendered container opening; record mesh, decomposition, grasp, fixture and inertial hashes. | Resolve identities and collision validity before collecting data. Do not substitute assets based on success rates. |
| 5.01 | Does reset restore the state sufficiently for sibling comparisons? | Replay identical commands from 8–16 archived roots, including contact and edge states. | Quantify replay variance; repair missing robot/controller/contact-history state when possible. Treat residual variance as measured noise. |
| 5.02 | Are actions, rotations and labels correctly aligned? | Identity/no-motion checks, one-axis commanded motions, round-trip rotations, timestamp and future-leakage tests. | Fix wiring failures before model comparisons. |
| 5.03 | Is each selected pivot task physically achievable with this tool and grasp? | Small privileged search or a verified scripted route on each track. Keep ordinary-start and pre-contact-start results separate. | Establish a feasible diagnostic subset; mark unsupported routes explicitly. A search failure is not proof of physical impossibility. |

### B. Identify usable physical interactions

| ID | Single question / changed factor | Small decisive test | Decision and next step |
|---|---|---|---|
| 5.04 | Can the screwdriver translate the object without flipping it? | Planar pushes with direction and contact-point variation on both tracks. | Freeze the first reliable push executor and its negative examples. |
| 5.05 | Can off-center contact change yaw while retaining support? | Add tangential/off-center actions to the frozen push setup. | Record yaw-versus-translation boundaries; exclude symmetry-equivalent yaw goals from capability claims. |
| 5.06 | Does the fixed low step enable a repeatable pivot? | Establish lower-edge contact, then push the upper region; vary one parameter per sibling. | Keep a reproducible transition or diagnose step acquisition, slip or torque failure. |
| 5.07 | Is table pivot feasible without using the step? | Change only the contact route, leaving the step present but inactive and all physics fixed. | Define the table-pivot operating range; do not improve it by silently increasing friction. |
| 5.08 | Can overhang be established while retaining recoverable support? | Test only approach-to-edge and controlled-overhang acquisition, without upward lifting. | Freeze the safe reachable overhang range and abort logic. |
| 5.09 | Can the exposed underside be lifted into a settled flip? | Start from verified overhang roots; compare lift parameters with identical approach state. | Separate underside accessibility from rotation/release failure. Report the preconditioned-start scope. |
| 5.10 | Can a first tip be followed by a second supported tip? | Start from recorded first-tip endpoints and test reacquisition plus a second rotation. | Admit a 180-degree route only after both transitions and final settling are measured. |
| 5.11 | Does contact feedback improve a fixed viable route? | Open-loop versus contact-closed execution on the same roots and primitive parameters. | Keep feedback components only with measured reliability benefit; executor changes create a new data version. |

### C. Build a small dataset with informative transitions

| ID | Single question / changed factor | Small decisive test | Decision and next step |
|---|---|---|---|
| 5.12 | Does primitive-guided play cover the required elementary transitions? | Collect the first bounded dataset independently for B and H; include pushes, yaw, available pivots and failures. | Audit a transition matrix and clips; repair empty relevant cells before expanding volume. |
| 5.13 | Do matched branches expose actionable pivot/slip boundaries? | Same root and primitive, perturb contact location or direction one variable at a time. | Retain informative sibling groups and measured action sensitivity; distinguish action effects from replay noise. |
| 5.14 | Is primitive guidance more data-efficient than uniform interaction? | Fixed root distribution, reset schedule and simulation-tick budget; change only action sampling. | Compare downstream ranking as well as coverage. Keep the more useful collector, not necessarily the richer graph. |
| 5.15 | Does global graph-indexed reset improve useful coverage? | Hold action sampling and budget fixed; compare local continuation with diverse archived-node resets. | Promote only with useful reachable transitions and downstream evidence; count restore overhead. |
| 5.16 | Do rare-transition priorities help beyond uniform archive reset? | Same archive mechanism, but prioritize undercovered contact transitions instead of uniform nodes. | Isolate graph prioritization from simply having more reset access. |
| 5.17 | Do constructed contact roots add useful data? | Add validated near-step, edge-standing or controlled-overhang roots to the frozen collector. | Record constructed versus reached provenance; require later transfer to ordinary-start control. |

### D. Answer the principal DiT-versus-ensemble question

Run this block separately for B and H before training a shared model. Each track uses its own model weights, normalizers and root split.

| ID | Single question / changed factor | Small decisive test | Decision and next step |
|---|---|---|---|
| 5.18 | Can the fresh ensemble fit the minimal dynamics task? | Tiny-set overfit, then root-disjoint prediction/ranking using scalar state/action inputs. | Establish a competent same-data reference or repair the shared representation. |
| 5.19 | Can a small DiT fit exactly the same task? | Same tiny-set and development evaluation, future-only diffusion and no identity/geometry tokens. | If training fit fails, investigate the implementation/optimization before collecting more data. |
| 5.20 | Is DiT better than the ensemble under the first practical budget? | Compare prediction, distribution score, sibling regret and latency with identical data and output horizon. | Classify as promising, inferior or inconclusive separately for B and H. Do not average away a failing track. |
| 5.21 | Is the DiT result caused by insufficient optimization? | One additional predeclared training pulse for both architectures, same data. | Continue only if curves show useful progress; report budget-dependent findings. |
| 5.22 | Does temporal resolution limit prediction? | Change action/future stride while keeping physical horizon, data roots and comparison budgets explicit. | Retain finer tokens only if transition prediction or ranking improves enough to justify cost. |
| 5.23 | Does diffusion target parameterization limit learning? | Diagnostic: compare epsilon prediction with one alternative, such as clean-state prediction, under the same DiT. | Select on development error/ranking; avoid a large simultaneous objective sweep. |
| 5.24 | Does explicit mode conditioning improve physical prediction? | Diagnostic: base DiT versus mode-conditioned DiT; add true-future modes only as a labeled oracle probe. | If oracle modes do not help, stop investing in a more complex mode classifier for this representation. |
| 5.25 | Is the benefit from attention rather than diffusion? | Diagnostic: deterministic Transformer with matched inputs/output representation and a comparable budget. | Attribute gains to sequence modeling or distribution modeling only as supported. |
| 5.26 | Does data volume, rather than architecture, explain the result? | One nested data increment with unchanged collection distribution; retrain both models. | Use paired learning curves to decide whether another increment is informative. |
| 5.27 | Is rare-event balancing useful without harming ordinary motion? | Change only training sampling weights on the same data. | Evaluate both natural-frequency and contact-balanced development panels; reject gains caused solely by changing the scoring mixture. |
| 5.28 | Is the architectural conclusion repeatable? | Freeze the best justified DiT and ensemble recipes; use fresh confirmation roots and additional training seeds. | Confirm a scoped conclusion or report inconclusive. This gates shared ID-conditioned scaling. |

### E. Establish model-dependent MPC and longer routes

| ID | Single question / changed factor | Small decisive test | Decision and next step |
|---|---|---|---|
| 5.29 | Does the online proposal pool contain useful actions? | Simulator ranking of the exact candidate pool on held-out starts. | If no useful candidate exists, repair proposals on development roots before blaming the WM. |
| 5.30 | Does offline ranking survive the online input contract? | Compare predictions and rankings at actual MPC decision states, using only deployable inputs. | Repair frame, timing, history or feedback leakage; report simulator replay separately. |
| 5.31 | Does DiT-MPC improve over ensemble-MPC? | Paired small closed-loop panel with common proposals, cost, executor and time allowance. | Confirm control benefit or retain the ensemble. Report each track and contact route independently. |
| 5.32 | Is the learned prediction necessary for the observed controller behavior? | Replace WM scores with a geometric or shuffled score while retaining the executor. | If actions/results barely change, diagnose heuristic bypass or weak score sensitivity before claiming WM-based planning. |
| 5.33 | Does stochastic scoring exploit DiT's predictive distribution? | Expected trajectory cost versus one calibrated risk-sensitive rule with a common sample budget. | Keep the rule only if success/loss tradeoffs improve; best-of-K truth selection is never a planner. |
| 5.34 | Does contact-closed execution preserve the model advantage? | Replace fixed command execution with the explicit feedback-consistent contract in Section 4.3. | Recollect or recondition if the executor changes dynamics; identify prediction/execution mismatch. |
| 5.35 | Does on-policy data repair errors at visited MPC states? | Add one bounded batch of training-only MPC roots with sibling branches, freezing architecture. | Evaluate on new roots; retain only if prediction and/or control improve. |
| 5.36 | Does a longer L1 horizon improve non-greedy planning? | Increase planning depth over reliable primitives with fixed total planning compute and shared candidates. | Retain if full-chain outcomes improve; identify accumulated error if they do not. |
| 5.37 | Does L2 add value beyond the best L1 planner? | Optional: learned primitive-conditioned physical transitions versus L1-only and simulator macro prediction. | Keep hierarchy only after matched improvement on preparation-plus-pivot or second-tip tasks. |
| 5.38 | Can ordinary-start execution reach and finish the edge route? | Compose approach, overhang, lift and settle from normal starts; compare edge-route enabled/disabled. | Establish route contribution and loss rate; success from pre-positioned edge roots alone is insufficient. |

### F. Expand one configuration axis at a time with IDs

| ID | Single question / changed factor | Small decisive test | Decision and next step |
|---|---|---|---|
| 5.39 | Do the independent models handle new positions/yaws on the original support? | Expand only continuous start-state ranges; identities, grasp and fixture remain fixed. | Test state coverage before introducing another category. |
| 5.40 | Does adding initial support states preserve performance? | Add one physically stable starting support state at a time, separately for B and H. | Regress old states and add data only for observed gaps. |
| 5.41 | Can a shared ID-conditioned model replace the two separate models? | Pool B and H, add object IDs, preserve the screwdriver/grasp/fixture; compare both architectures to separate per-object references. | Establish in-domain multi-object learning without geometry. A constant tool ID adds no information yet. |
| 5.42 | Can the model condition on multiple rigid grasp poses? | Add a few stable full-SO(3) grasp transforms; the grasp stays frozen during each episode. | Keep object/tool IDs and supply the numerical grasp transform; audit old-grasp regressions. |
| 5.43 | Can the shared model expand to more seen object categories? | Add one target category at a time, then a small balanced group; keep tool/grasp/fixture fixed. | Maintain per-category data and results. IDs denote exact instances unless a separate category label is explicitly defined. |
| 5.44 | Can it expand to more seen tool categories? | Add one tool at a time with one registered grasp; use object and tool IDs. | Reassess physical route coverage for each tool; report in-domain performance only. |
| 5.45 | Can it handle fixture presence, pose and height variation? | Separate sub-runs for no fixture, pose variation, then height/shape variation within 0–10 mm. | Each sub-run changes one factor; use IDs plus low-dimensional poses/dimensions, without point-cloud encoding. |
| 5.46 | Does ID conditioning support unseen combinations of seen identities? | Hold out tool–object–grasp–fixture combinations while retaining each identity in training. | Report compositional generalization, not unseen-category generalization. |
| 5.47 | Can the same dynamics checkpoint support different task goals? | Change only MPC objectives: reposition, yaw, face change and repose, with declared goal-independent WM training. | Demonstrate goal/task reuse without retraining the WM; preserve task-specific episode caps. |

### G. Replace IDs with geometry and establish the final scope

| ID | Single question / changed factor | Small decisive test | Decision and next step |
|---|---|---|---|
| 5.48 | Can a PointNet latent replace object IDs without losing ID performance? | Same data and planner; replace only the object embedding with metric-scale-aware object geometry. | Keep a geometry-conditioned branch only after matched ID competence; do not infer OOD ability yet. |
| 5.49 | Can geometry replace tool and fixture identities? | Two sequential sub-runs: tool PointNet first, then fixture encoding; retain numeric grasp and relative poses. | Compare to the frozen ID reference and preserve full mounted geometry for feasibility. |
| 5.50 | Does geometry enable unseen-instance and unseen-category prediction/control? | Separate untouched instance and category splits, absent from play, resets, fitting and hyperparameter selection. | Evaluate both architectures; report actual training exposure, including reused checkpoints. |
| 5.51 | Do local contact patches add value beyond global geometry? | Add proposal-derived tool/object/support patches to the promoted geometry model. | Keep only with ranking/control gains on cavity, thin-tip or edge cases; no true-future contact inputs. |
| 5.52 | Does dual-graph play improve the working geometry-conditioned pipeline? | Fixed primitive bank: compare uniform continuation, primitive-guided play, L1 graph reset, then added L2 contact-transition guidance. | Use matched simulation budgets and two reporting views: equal data volume and equal collection time. Reject node-count-only claims. |
| 5.53 | Can the model select effective tools, grasps and fixtures? | Separate tool, grasp and fixture selection experiments before joint selection; simulator selection is a diagnostic reference. | Compare fixed universal, random and geometric selections. Distinguish task-specific choice from one general-purpose choice fixed on development tasks. |
| 5.54 | Do held tools and environmental routes expand bare-gripper capability? | Paired bare-gripper/held-tool and support-route ablations with comparable reachability, planning and execution budgets. | Report supported capability differences; this does not establish parity with multifinger hands. |
| 5.55 | Does the selected pipeline scale to the largest valid library? | Staged enlargement to the verified maximum tool/object library; freeze recipes before the final paired benchmark. | Report ID, unseen combinations, unseen instances and unseen categories separately, with full denominators and failures. |

## 8. Dependencies and stop rules

The shortest path to the user's primary answer is:

```text
5.00–5.03: validate the two systems
    → 5.04–5.06: push, yaw and one feasible pivot route
    → 5.12–5.13: small primitive/matched dataset
    → 5.18–5.20: separate ensemble-versus-DiT comparisons
    → only the relevant diagnostics in 5.21–5.27
    → 5.28: confirm the architecture finding
    → 5.29–5.31: test whether it helps MPC
```

Table pivot, edge lift, second-tip and collection-method ablations can be added as their prerequisites become available. They should not postpone the first architecture answer. When a change is promoted, repeat the previously passed short regression panel, not every historical benchmark.

After a comparison fails, select the next experiment using the observed signature:

| Observed signature | Next diagnostic |
|---|---|
| Both models fail the tiny-set fit | Input/target alignment, action units, rotation decoding, padding and optimizer checks. |
| Ensemble fits; DiT does not | Diffusion implementation, normalization, target parameterization, noise schedule and training stability. |
| Both fit training but fail independent roots | State observability, root coverage, representation or overfitting; one factor per retry. |
| DiT has better distribution scores but worse ranking | Sample aggregation, calibration, cost sensitivity and near-tie analysis. |
| Oracle candidate ranking also fails | Proposal/executor coverage or inadequate planning depth; keep architecture fixed. |
| Learned ranking works offline but not online | Future-information leakage, nominal-versus-realized commands, frame mismatch or on-policy state shift. |
| Both models work locally but shared ID models fail | Negative transfer, imbalance, per-configuration data scarcity or missing grasp/fixture state. |
| IDs work but PointNet does not | Geometry frame/scale, cavity sampling, encoder capacity or training; do not immediately expand the library. |

Do not require DiT to win in order to close a subphase. A useful negative answer is a completed result. An inconclusive finding should state exactly what additional budget or diagnostic would distinguish the remaining explanations. Do not repeatedly relabel the same development roots as untouched confirmation data.

## 9. Data, graph and evaluation integrity

Store root ancestry, physical reset state, controller internal state where available, primitive parameters, nominal commands, executed commands, measured states, contact pairs, support changes, termination and replay error. Separate construction resets from physical edges. A reset into an unstable state is an initialization event, not evidence that the agent can reach that state from an ordinary start.

Split before branching: all descendants, sibling actions, overlapping windows, perturbed replicas and reused snapshots of a root belong to one split. Near-duplicate starts need grouped handling. No train/test split by individual tick or window. Normalizers, graph priorities and candidate tuning use training/development data only.

Initially keep the interaction graph as an archive/index over physical states and observed actions. Add a primitive/contact-transition graph only when its edges have measured outcomes and repeatability. A learned edge label requires held-out transition validation; a hand-labeled contact graph should be called hand-labeled. Record both graph coverage and the downstream effect of using the graph.

Use two evaluation views: natural task/start frequencies and a fixed diagnostic panel balanced over relevant contact transitions. Keep both fixed within each comparison. Include no-contact and no-motion negatives. Do not remove failed actions to improve the distribution, and do not equate a balanced training sampler with a balanced evaluation distribution.

For support changes, distinguish transient tilt, changed resting support, stable 90-degree reorientation, and completed 180-degree reorientation. Define positional/orientation tolerances and a settling dwell before evaluation. Use common episode limits by task class, with longer allowance for multi-stage flips; do not allocate extra time based on which method is struggling. Report simulation time and real planning time separately, including whether simulation pauses during inference.

The final library is whatever the audited repository actually contains; the historical 47-tool library and 480-scene panel are references to verify, not automatically the new benchmark size. Use small pilots until the major gates pass. A final confirmatory comparison may use at least 400 paired episodes per principal method if resources and uncertainty justify it, but no early subphase inherits that requirement.

## 10. Repository integration and execution policy

Use the existing repository layout with a new Phase 5 namespace:

```text
docs/cross_effector_wm_5/PLAN_5.md             # this high-level plan
docs/cross_effector_wm_5/ASSETS_5.json         # create after asset verification
docs/cross_effector_wm_5/DECISIONS_5.md        # one verdict per completed subphase
docs/cross_effector_wm_5/RESULTS_5.md          # current verified findings
docs/cross_effector_wm_5/HANDOFF_5.md          # next informative experiment and resume command
configs/phase5/                              # versioned experiment manifests
scripts/v5/                                 # orchestration and analysis
src/opportunistic_play/phase5/               # isolated experimental modules
results/phase_5/<subphase>/<track>/<run_id>/  # immutable runs and model states
interesting_results/5/<subphase>/            # short qualitative evidence
```

Only this plan is created at planning time; the remaining paths describe future outputs. Preserve historical records and current user edits. Reuse tested interfaces after inspecting them, especially `scripts/v41/play41.py`, `src/opportunistic_play/phase41/chunks41.py`, `src/opportunistic_play/phase41/dit41.py`, `src/opportunistic_play/phase41/ditwm41.py`, the Phase 3.11 executor and existing graph collectors. The Phase 4.1 token builder includes geometry and cannot be adopted unchanged for the scalar-only experiment. Do not inherit its future padding or controller assumptions without checking them against Section 4.

Before future execution, inspect actual active jobs, RAM/VRAM, GPU temperature and free disk. Historical handoffs describe disk and thermal pressure; those are warnings to recheck, not current measurements. Use the supported guarded runner, one bounded GPU training job at a time, and memory-sized data loading. Avoid resource-intensive parallel collection during thermal throttling. Preserve Chrome and unrelated user processes.

Each training pulse and collection batch must be interruptible and resumable from disk. Save optimizer/RNG state and manifests atomically. Resume from completed artifacts rather than trusting queue completion flags. If an earlier phase is still running, schedule Phase 5 around it; this planning request does not authorize stopping its jobs or starting a long experiment chain.

Prioritize a single informative experiment at a time. There is no minimum 12-, 15- or 20-hour runtime. Every additional pulse must state the uncertainty it will resolve. Do not render long mosaics before obtaining the decisive quantitative result.

## 11. Evidence and reporting

Each subphase should leave a compact result card containing the hypothesis, changed factor, frozen controls, actual sample counts, model/data provenance, metrics against the named baseline, uncertainty, failure examples and the next decision. Retain all measured negative results.

Use short clips with a direct purpose: one typical success, one typical failure and one disagreement between methods where available. For predictor comparisons, show the same initial state and action, the simulator trajectory, ensemble predictions and DiT samples, with uncertainty and measured errors. Never present the retrospectively closest DiT sample as the actual planned future. For graph/reset experiments, show root provenance and physical edges; label resets distinctly. For controller comparisons, use paired starts/goals and report measured outcomes.

Follow `CLAUDE.md` video conventions: original simulation speed, readable sidebars, correct goal display, simulated force channels, synchronized comparisons and honest terminal holds. Expand to a 3×3 mosaic only after enough distinct evaluated episodes exist. Early fixed-configuration experiments have no unseen-category panels and should not be illustrated as if they do.

Apply the repository embodied-AI writing standard to reports: question, method, evidence, interpretation and next test. Explain proposed claims conditionally. The final paper should name DiT as the preferred model only if the architecture and control comparisons support it; otherwise preserve the ensemble result and explain the scope of the diffusion findings.

## 12. Relevant repository evidence

- [Phase 3.12 report](../cross_effector_wm_3_12/REPORT_312.md): the previous DiT improved some sample-distribution diagnostics but did not improve the reported ensemble ranking/control comparisons. This motivates separating distribution quality from action selection.
- [Phase 4.1 report](../cross_effector_wm_4_1/REPORT_41.md): short training screens did not establish a mode/local-geometry advantage; replay variability and partial closed-loop results require scoped interpretation. Recheck its latest status before execution.
- [Phase 4.2 results](../cross_effector_wm_4_2/RESULTS_42.md): the inspected record prepares data-volume/diversity manifests; it is not completed evidence of a scaling law.
- [Historical object manifest](../cross_object_2_8b/SPLIT_V3.json): asset identities and archived dimensions for the long box and turquoise container.
- [Phase 3.10 geometry results](../cross_effector_wm_3_10/RESULTS_310.md): corrected decomposition and cavity audits; preserve the distinction from earlier convex-hull physics.
- [Repository communication and experiment standard](../../CLAUDE.md) and [embodied-AI writing skill](../../skills/embodied-ai-paper-writer/SKILL.md): evidence, provenance and presentation requirements.

The next concrete action during execution is subphase 5.00, followed by the shortest path in Section 8. The first deliverable is a defensible answer for each separate screwdriver–object system: whether DiT learns the dynamics, whether it outperforms the matched ensemble, and whether any advantage reaches MPC.
