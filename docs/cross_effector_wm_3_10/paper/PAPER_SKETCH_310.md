# Object Manipulates Object: Opportunistic Manipulation with Held Object via Hierarchical World Model

<!-- Original header (2026-11-16, before results):
> Phase 3.10 working paper sketch · 2026-11-16 · Proposed method and validation, not completed experimental findings. Prepared for a five-page main-text layout: approximately one page for abstract/introduction, half a page for related work/hypotheses, two pages for method, one page for evaluation, and half a page for limitations/conclusion. References and editorial notes follow. Markdown has no fixed pagination; a five-page PDF has not been compiled. Execution instructions: [PLAN_310.md](../PLAN_310.md).
-->
> Phase 3.10 paper sketch · updated 2026-11-16 22:24 CET · **All Phase 3.10 evaluations are final** (development 22:12, holdout 22:03; RESULTS_310 §2–§9). The compiled paper is [main.pdf](main.pdf) (sources in this folder; `latexmk -pdf main.tex`): five pages of main text plus one page of references. The abstract and conclusion below now state the measured results; the method sections describe the method as designed (as implemented: METHOD_310.md). Execution instructions: [PLAN_310.md](../PLAN_310.md).

## Abstract

<!-- Original abstract (before results; replaced 2026-11-16 22:24):
A robot already holding an object can use it as a temporary end-effector to manipulate another object without first placing and regrasping. However, planning such opportunistic manipulation requires reasoning about how held-object geometry, grasp configuration and environmental contacts jointly determine motion, especially during changes of support face. We introduce BA-H²MPC, a geometry-conditioned hierarchical world-model planner for opportunistic manipulation. The proposed method collects demonstration-free play through a graph of short physical transitions and a graph of contact-primitive transitions. These graphs support learning at two timescales: a short-step dynamics model and a primitive-conditioned model that predicts physical states after feedback-controlled interactions. At deployment, the planner reasons over contact sequences, refines immediate actions and executes them with contact feedback. We study reorientation, repositioning and joint pose goals using tabletop pivots, low fixtures and controlled table-edge maneuvers. A matched evaluation will separate failures of action coverage, prediction, ranking and execution, and test whether learned planning closes the gap to simulator-based candidate evaluation. Quantitative Phase 3.10 results remain pending; neither oracle-level control nor robust cross-category generalization is claimed in this draft.

**TL;DR:** Learn tool-conditioned physical dynamics from cross-tool play to plan contact-rich manipulation using environmental support, and reuse those predictions for category-specific or general-purpose tool and grasp selection.
-->
A robot that already holds an object can use it as a temporary tool, pushing, pivoting and re-posing other objects against the table or a low fixture instead of regrasping. However, turning a target onto another support face requires choosing among whole contact primitives whose outcomes a short-horizon model does not reveal, and earlier evidence attributed the remaining failures to how a learned macro model ranks candidate primitives. In this work, we present a corrected-geometry evaluation of a hierarchical world-model planner and a counterfactual adaptation of its macro model. The planner couples a tick-level world model with a macro model that predicts the settled outcome of each deployed contact primitive and ranks primitive routes for a local model-predictive controller; we fine-tune the macro model on 14,296 candidates executed from the same saved simulator states, with a ranking-consistency loss, while every target collides as its concave convex-decomposition geometry. Fine-tuning fits the training scenes but does not reduce ranking regret on held-out scenes. In closed loop the adapted planner wins 2 and loses 10 of 87 paired support-face changes against the unadapted one (p = 0.039) and ties it on 177 untouched trials over two seeds (197 vs. 199 successes in 287 trial–seed pairs). Ranking the same pool by simulated outcomes is no better than the learned ranking, and at a face-change start state a finishing candidate exists in only 3 of 85 candidate groups. These results suggest that, with true object geometry, the content of the candidate pool rather than its ranking limits learned planning of support-face changes.

## 1. Introduction

Consider a robot holding an object for one task when another object needs to be moved. Placing the held object, manipulating the target and recovering the original grasp introduces an additional sequence of actions. An alternative is to use the held object itself. We call this setting *opportunistic manipulation*: the tool is determined by what is already in hand, rather than necessarily chosen for its intended function. Using an umbrella to retrieve an object beneath a sofa illustrates purposeful repurposing; nudging or turning an object with something already held illustrates opportunistic use. Retrieval motivates the broader framework but lies outside the present experimental scope.

Dexterous hands provide multiple independently controlled contacts, offering flexibility in how forces and motions are generated. This flexibility also requires coordinating articulated mechanisms and estimating their interactions. Environmental support offers a complementary source of dexterity: a tabletop, blocker or edge can provide constraints that a hand would otherwise need to supply. A held object further changes the effective contact geometry. Existing work has already demonstrated non-prehensile manipulation through grasped objects using extrinsic contact-mode control [1]. The question here is not whether this form of manipulation is possible, but whether learned dynamics can support planning across diverse held objects, grasp transforms and environmental configurations.

Three difficulties motivate our approach. First, short interactions predominantly reveal sliding and ordinary pushing, whereas a support-face change requires a connected sequence of establishing contact, maintaining a pivot, rotating and releasing. Second, predicting the next small motion does not necessarily identify an action that enables a later manipulation. Third, a model of a nominal primitive can be misleading when the deployed feedback executor terminates early, loses contact or spends its budget navigating. More data and longer recursive rollouts do not independently resolve these mismatches.

Our research question is: **Can an executor-aligned, geometry-conditioned hierarchy of physical dynamics make cross-tool contact planning more reliable than short-horizon prediction alone?** We propose BA-H²MPC, a geometry-conditioned hierarchical world-model planner for opportunistic manipulation. Its candidate technical contribution is the coupling of two-level data acquisition with two-level physical prediction and contact-feedback execution. The intended contributions are:

1. **An opportunistic manipulation benchmark** separating supplied held-object configurations from optional tool/grasp selection, with diverse target geometries and controlled environmental support.
2. **A tool-conditioned hierarchical dynamics method** trained on cross-tool dual-graph play, with both short-step and executor-aligned macro predictions conditioned on explicit geometry.
3. **A planning and configuration-selection evaluation** testing whether these predictions improve manipulation and tool/grasp choice, with simulator substitution and matched ablations identifying the remaining gap.

These are proposed contributions. Their empirical strength must follow from the validation below, not from the architecture alone.

## 2. Related Work and Hypotheses

### Extrinsic Dexterity

Contact-mode control already provides a principled basis for manipulating external objects using grasped objects. Oller et al. optimize poses and forces under tactile, kinematic and frictional constraints, including planar sliding and pivoting [1]. We therefore do not claim novelty for contact-feedback pivoting or for using one object to manipulate another. Our proposed emphasis is cross-geometry physical prediction and learned selection among contact sequences. A comparison with [1] must acknowledge its tactile sensing and modeling assumptions rather than treating a simplified force-feedback controller as a reproduction.

### Task-Agnostic and Hierarchical World Models

DINO-WM learns predictive visual features from offline trajectories and plans toward observational goals without a task-specific reward model [2]. SkiMo predicts skill outcomes to support planning over longer timescales [3]. HWM learns dynamics at multiple temporal scales [4], while H-JEPA additionally uses distinct learned abstraction levels for top-down planning [5]. These establish that temporal abstraction and task-agnostic prediction are not, individually, new. BA-H²MPC instead tests a contact-structured hierarchy in which macro actions refer to the actual feedback executor, with held-object geometry and grasp pose entering both model levels. Structured physical-state predictions are a deliberate modeling choice, not a claimed reproduction of visual latent planning.

### Play and Reset-Based Exploration

PlayPolicy learns a play policy from human play, uses it for autonomous data collection and proposes action sequences for world-model MPC [6]. OmniReset studies dexterity through diverse resets and large-scale reinforcement learning [7]. These motivate two distinct design choices: behavior diversity and state-initialization diversity. In contrast, our proposed collector uses geometry-defined primitives without human demonstrations and retains global branches of a physical transition graph. This introduces its own prior—the primitive library—and does not make the setting categorically more difficult or more general than either prior work.

We will test three hypotheses. **H1:** executor-aligned macro predictions improve feasible candidate ordering and closed-loop face changes beyond an equally equipped flat planner. **H2:** global dual-graph collection improves rare-transition prediction and control at matched charged interaction budgets. **H3:** geometry-conditioned physical predictions support tool/grasp selection on held-out combinations without simulator-based selection at test time. An ensemble-versus-diffusion comparison is a secondary architecture study; no model family is presumed superior.

## 3. Method

We describe BA-H²MPC, a geometry-conditioned hierarchical world-model planner for opportunistic manipulation. The proposed architecture connects data collection, prediction and execution through a shared primitive interface. The following schematic specifies these dependencies; it is an architecture sketch, not an experimental result.

```text
Diverse validated roots + current MPC states
                  ↓
Short-transition graph ⇄ contact-primitive graph
        global resets, branching and matched failures
                  ↓
Geometry-conditioned physical prediction
       L1: short-step state dynamics
       L2: feedback-primitive macro dynamics
                  ↓
Contact-route search with L2
                  ↓
Dense MPC36-style proposals → IK/geometry/support filters
                  ↓
L1 refinement + preserved anchor/diverse alternatives
                  ↓
Bounded navigation → contact-feedback execution
                  ↓
Observe, settle/refine, replan; return training states to collection
```

### 3.1. Problem Formulation

Let the context contain tool, target and fixture geometry, the gripper-to-tool transform, and available physical parameters. The state contains object and robot poses and velocities, support/contact descriptors and remaining execution budget. The primary simulation study assumes access to structured state and measured simulator contacts. It is not an end-to-end vision-only or real-robot demonstration.

The planner outputs bounded robot control segments to achieve a target orientation, position or joint pose. In the primary setting the tool is rigidly attached at a supplied grasp transform: the transform varies across configurations but remains frozen within an episode. Tool-in-gripper slip is excluded from this setting; object slip, contact loss and falls remain physical failure modes. A separate physical-grasp study evaluates retention rather than silently changing this assumption.

We represent each primitive by its family, geometric contact parameters, force/motion references and termination budget. Families cover direct table pivot, fixture seating and pivoting, low-side insertion/poke or lever actions when collision-feasible, and controlled edge-assisted flipping. A primitive is a feedback policy with a stopping rule, not an open-loop endpoint displacement. Fixtures are absent or at most approximately 10 mm high. Edge experiments require a genuinely reachable physical table edge, not the historical workspace cutoff.

### 3.2. Two-Level Play Acquisition

The fine graph stores complete simulation states connected by short control segments. The macro graph indexes support/contact configurations and aggregates observed primitive transitions, including failures and their physical endpoints. Discrete contact labels may be prescribed; transition statistics and geometry-dependent predictions are learned from data. A coarse graph edge is evidence of a transition in some contexts, not proof of feasibility everywhere within its node.

Collection branches several actions from a saved root and retains every valid outcome. The next expansion root is sampled globally from the accumulated graph rather than restricted to the locally best child. A bounded sampling mixture covers underexplored modes, model disagreement, successful and failed pivot boundaries, ordinary interaction and on-policy states. Diverse initializations include alternative support faces and fixture-adjacent or supported edge-balanced configurations. Each reset is checked for interpenetration, support consistency and plausible dynamics; synthetic roots remain distinguishable from physically reached states.

This design targets complete contact establishment–rotation–release sequences. A useful success is locally perturbed to obtain matched failures, such as a slightly displaced contact that slides instead of pivoting. All branches, failed attempts and reset validation contribute to the interaction budget. Root lineages remain within one train/validation/test split, preventing adjacent branches from leaking across evaluation boundaries. The deployed executor's version, budget and termination reason accompany every macro label.

### 3.3. Geometry-Conditioned Hierarchical Dynamics

Both levels encode tool, object and fixture point clouds with metric scale and relative transforms. A PointNet-style representation is a proposed starting point; local contact-patch descriptors retain distinctions between usable surfaces on the same tool. Tool and object IDs are used only for indexing and evaluation strata, not learned identity embeddings. Missing physical properties are represented by history or uncertainty, not hidden test-time simulator parameters.

The two predictive interfaces are

\[
p_\theta(x_{t+1}\mid x_t,a_t,c),\qquad
p_\phi(x_{t+\tau},\tau,m_{t+\tau},b\mid x_t,u,c,\eta).
\]

Here, \(c\) is the geometry/grasp context, \(u\) is the primitive, \(\eta\) specifies its executor and budget, \(m\) is contact/support mode, and \(b\) is the physical termination event. L1 predicts the next control interval. L2 predicts what executing the feedback primitive actually produces, including its duration, rather than whether a task succeeds. The macro output includes the robot/tool configuration needed to initialize subsequent predictions, not only the target object's final pose.

Training combines robust translational and velocity losses, rotation-aware losses and physical contact/termination supervision. An ensemble estimates disagreement; held-out calibration measures whether its uncertainty predicts errors. Mode-balanced batches preserve rare pivots without replacing the ordinary interaction distribution. If sliding and pivoting remain strongly multimodal, a conditional generative macro model is compared with the ensemble under matched data and inference budgets. The planner retains distinct outcome samples rather than treating their average as a physically valid maneuver.

We additionally test decision-relevant consistency using simulator branches from identical training states. Several hindsight geometric goals define costs of the observed physical outcomes. A consistency term penalizes reversed candidate ordering when those costs are recomputed from predicted states. It remains an auxiliary loss on physical predictions, not a task-success head. This introduces a training goal distribution, which must be disclosed and tested for transfer. Endpoint accuracy, candidate ordering and closed-loop success are measured separately.

### 3.4. Hierarchical Planning and Contact Execution

The planner preserves the established short-horizon controller as an anchor while adding macro contact routes. Dense geometric proposals undergo IK waypoint checks, workspace tests and full mounted-tool/gripper collision sweeps. L2 searches short sequences such as approach → fixture contact → pivot, including preparation actions that temporarily increase goal error. An anchor candidate and family-diverse alternatives survive the shortlist so that an inaccurate macro prediction cannot eliminate every useful immediate action.

For a candidate route \(U\), planning minimizes a cost of physical predictions:

\[
J(U)=\mathbb{E}[d_g(\hat x_T)]
 +\lambda_\tau\mathbb{E}[\tau_U]
 +\lambda_r R(\hat x_{0:T})
 +\lambda_u\mathcal U(U).
\]

The normalized pose distance \(d_g\) expresses the current staged objective; \(R\) penalizes pathwise support loss, excessive interaction and object loss; \(\mathcal U\) reflects calibrated predictive uncertainty. These terms are evaluated on consistent horizons. An endpoint-only L2 cannot certify path safety: intermediate predictions or conservative geometric checks are required, followed by L1 refinement of the immediate action. The coefficients and uncertainty rule are selected on development tasks and frozen before holdout evaluation.

For joint pose goals, orientation is optimized first, followed by full-pose refinement with hysteresis. A completed face change triggers settling, support-face re-identification, yaw refinement and position correction. The contact executor regulates interaction from measured feedback, advances an arc according to actual rotation, pauses when progress stalls, detects support slip and recovers contact when possible. Navigation has a cumulative budget and repeated unreachable approaches terminate promptly. Only a short segment is executed before observation and replanning.

Table-edge manipulation is an additional route, not a blanket relaxation of safety. The object is transported toward a physical edge, a bounded overhang is established, and a maintained tool contact supports the intended rotation and recovery. Stable-support margins are required before and after the maneuver; during tipping, contact and wrench checks replace a static-COM constraint that would prohibit rotation. Unexpected outward motion or contact loss triggers inward recovery or abort. These are safeguards to evaluate, not formal guarantees against falling.

### 3.5. Tool and Grasp Selection

The same dynamics interfaces can score alternative tools and grasp transforms before an episode. Geometrically plausible grasps are synthesized from surface contacts across SO(3), filtered for jaw width and clearance, and retained with pose diversity. Physical retention testing remains distinct from this geometric screening. Multiple exposed contact patches are considered for each mounted tool, including both ends where appropriate.

We separate a universal fixed configuration, an object-category-specific configuration and scene-conditioned selection. Universal and category choices use training/development tasks only; per-scene selection uses learned predictions without privileged simulator evaluation. The opportunistic setting retains its supplied tool and grasp throughout. Fixture layout selection, when allowed, is a separately reported design problem, not an uncharged capability of fixed-environment manipulation.

## 4. Evaluation and Baselines

The evaluation will answer three questions: (1) Does the hierarchy improve stable face changes and reduce the same-pool simulator gap? (2) Does dual-graph collection improve decision-relevant predictions at matched interaction cost? (3) Do those predictions support held-out tool/grasp selection? All initial Phase 3.10 experiments are planned in simulation; no new completed trial count is available at handoff.

### Benchmark and Metrics

We begin with six tools, four grasps per tool and six object categories under fixture/no-fixture conditions. A stratified one-third development panel precedes a frozen evaluation on the largest audited historical asset library. Reorientation, repositioning and joint-pose tasks are separated, with support-face changes reported independently of yaw changes. Fresh holdouts distinguish unseen combinations from unseen geometries; previously evaluated historical panels are not called untouched. Corrected convex decomposition and textured visuals are used throughout, with physical cavity checks where insertion matters.

Primary outcomes are settled task success and stable face-change success (higher is better), together with object-loss rate, time and planning compute (lower is better). Prediction metrics include translation/rotation error by horizon and contact mode, support-transition accuracy, calibration and same-state candidate regret. Regret is the simulator-evaluated cost of the learned choice minus the best evaluated cost in that same candidate pool. Independent L1 accuracy and L2 composition error are both reported.

Paired trials share initial states, physics draws, grasp and geometry. At least two evaluation seeds are planned; intervals aggregate paired outcomes with trial-level clustering rather than treating repeated seeds as unrelated scenes. Timeouts, invalid executions and missing records receive explicit denominators and reason codes. The target of being within five percentage points of the same-pool oracle is a development objective, not a claim of equivalence without a suitably narrow interval.

### Compared Methods

The principal baseline is the historically strongest controller rerun under corrected geometry. A matched **flat planner** removes L2 while keeping the primitive library, executor, data and feasibility checks. A **same-pool simulator oracle** replaces learned predictions with SAPIEN rollouts at each decision; its simulator calls and latency are reported. A separately named **expanded-search oracle** adds route/parameter search and diagnoses repertoire limitations, but is not used to attribute its entire advantage to model error.

Related-work-inspired baselines include flat task-agnostic planning motivated by DINO-WM [2], macro dynamics planning motivated by SkiMo [3], and multiscale planning motivated by HWM/H-JEPA [4,5]. A PlayPolicy-inspired proposal or diffusion comparison [6] requires explicit disclosure of changed data and action interfaces. These are adaptations unless official implementations and original assumptions are faithfully reproduced. Bare-gripper and no-fixture controls test the contribution of the held object and environmental support. Parameter counts, training data and inference budgets accompany architecture comparisons.

### Ablations and Diagnostic Evidence

To test the hierarchy, compare L2 against both short-horizon and compute-matched longer-horizon L1 planning. To test collection, compare uniform continuation, local best-child continuation and global dual-graph resets at matched charged ticks. Remove ranking consistency, contact feedback and individual extrinsic routes separately. Compare diverse versus historical grasps, multiple versus single contact patches, and rigid versus physical retention on a declared matched subset. Expensive ablations may use smaller panels, with their scope made explicit.

Visual evidence will show successes and failures: a 30-minute rollout mosaic, 20-minute play/graph documentary, 20-minute prediction comparison, and paired controller videos across dozens of scenes. Measured errors and predicted states must be distinguished from actual simulation. Every clip carries context, seed, checkpoint and geometry labels; repeated playback is disclosed rather than counted as new interaction. No Phase 3.10 quantitative result or video is yet available.

## 5. Remaining Problems and Sim-to-Real Plan

First, structured state and simulator contacts bypass perception uncertainty. A hardware study should replace them with tracked object/tool poses and calibrated wrist or tactile contact estimates, then quantify estimation sensitivity before claiming transfer. Second, rigid attachment excludes grasp compliance and retention failures. A matched physical-grasp study should identify which learned predictions survive measured attachment variation before extending the primary claims.

Third, hand-defined primitives constrain reachable behaviors, and a larger oracle may expose missing actions rather than model error. Counterfactual audits should therefore guide repertoire changes and verify them before collecting more data. Fourth, synthetic resets and corrected geometry do not guarantee realistic contact dynamics. Root provenance, friction/mass perturbations and physical insertion/pivot checks provide tests of that gap; empirical hardware calibration remains necessary.

The staged hardware plan starts with slow central-table pushing and pivoting, then a low fixture, and only afterward bounded overhang under independently validated support monitoring. Table-edge safeguards must be tested with conservative limits and an appropriate catch setup before autonomous hardware trials. Retrieval from soft supports and broader opportunistic tasks remain Phase 4 extensions, not evidence for the present method.

## 6. Conclusion

<!-- Original conclusion (design stage; replaced 2026-11-16 22:24):
We presented the design of BA-H²MPC, a geometry-conditioned hierarchical world-model planner for opportunistic manipulation. The proposed coupling aligns short-transition and contact-primitive data with physical predictions at corresponding timescales, while retaining contact feedback during execution. The validation plan separates candidate coverage, prediction, ranking and execution so that an improvement can be attributed to a mechanism rather than additional tuning. Whether this design improves face changes and approaches simulator-based planning remains to be established. We aim for the resulting evidence to clarify when hierarchical dynamics genuinely help a robot manipulate with an object already in hand.
-->
We presented a corrected-geometry evaluation of BA-H²MPC, a geometry-conditioned hierarchical world-model planner for opportunistic manipulation with a held object, together with a counterfactual adaptation of its macro model. Fine-tuning on same-state candidate sets fitted the training scenes (training-scene regret 19.4 → 9.3) but did not transfer to new ones (held-out regret 16.6 → 15.9, n.s.), and the adapted planner did not outperform the unadapted planner on development (2 / 10 paired face changes, p = 0.039) or holdout trials (197 vs. 199 of 287 trial–seed pairs, p = 0.86). With concave target geometry, ranking the existing route pool by simulated outcomes gave no measurable gain (development 9 / 10, holdout 6 / 4 paired face changes), removing the route step changed success by at most two trials, and a candidate that finishes a face change was available at 3 of 85 face-change start states. Progress on support-face changes therefore depends on what the planner proposes more than on how it ranks the proposals; the next experiment should measure the coverage of extended proposals (table-edge flips, synthesized grasps) under the simulator oracle before training a ranker on them.

## References

The following primary-source pages were checked on 2026-11-16 for title and high-level claims. Full-paper/official-code audits are still required before reproductions or detailed architectural claims.

1. Miquel Oller, Dmitry Berenson and Nima Fazeli. [Tactile-Driven Non-Prehensile Object Manipulation via Extrinsic Contact Mode Control](https://arxiv.org/abs/2405.18214), 2024.
2. Gaoyue Zhou, Hengkai Pan, Yann LeCun and Lerrel Pinto. [DINO-WM: World Models on Pre-trained Visual Features enable Zero-shot Planning](https://arxiv.org/abs/2411.04983), 2024; revised 2025.
3. Lucy Xiaoyang Shi, Joseph J. Lim and Youngwoon Lee. [Skill-based Model-based Reinforcement Learning](https://arxiv.org/abs/2207.07560), 2022.
4. Wancong Zhang et al. [Hierarchical Planning with Latent World Models](https://arxiv.org/abs/2604.03208), 2026.
5. Wancong Zhang, Basile Terver, Michael Rabbat, Yann LeCun and Randall Balestriero. [H-JEPA: End-to-End Learning of Hierarchical World Models for Visual Planning](https://arxiv.org/abs/2610.06805), 2026.
6. Botao He, Yiming Dou, Yiannis Aloimonos, Jitendra Malik, Akash Sharma and Ruoshi Liu. [PlayPolicy: Dexterity from Supervised Play](https://arxiv.org/abs/2610.22340), 2026.
7. [OmniReset: official documentation and paper link](https://uw-lab.github.io/UWLab/main/source/publications/omnireset/index.html), *Emergent Dexterity via Diverse Resets and Large-Scale Reinforcement Learning*. Author list and full bibliographic metadata to verify from the paper before submission.

## Editorial and Evidence Notes — Not Part of the Five-Page Main Text

- Canonical descriptor: **BA-H²MPC, a geometry-conditioned hierarchical world-model planner for opportunistic manipulation**. Retain the existing working method label without inventing an unverified expansion. “Tool” denotes a held object used as a temporary end-effector, not necessarily a purpose-built tool.
- The candidate novelty is the tested coupling of geometry, dual-graph collection, executor-aligned macro prediction and hierarchical decisions. Do not claim to originate extrinsic dexterity, contact primitives, hierarchical WMs or diverse resets.
- The historical Phase 3.9 handoff reports 487/682 successes for ours39 versus 462/682 for each of ours38b_s and ours36 on its two-seed evaluated panel. Those are **old hull-physics results**, not Phase 3.10 evidence. Its corrected-decomposition development check reports 123/180 versus 111/180 for the corresponding grasp-selected and prior hybrid configurations. Source: [HANDOFF_39.md](../../cross_effector_wm_3_9/HANDOFF_39.md). These panels, configurations and physics must not be pooled into a new result table.
- Replace the abstract's pending-results statement only after a frozen comparison is complete; report a delta, named baseline, exact denominator, uncertainty and geometry protocol. Negative results stay in the paper if they bear on the hypotheses.
- Add the verified final manifest counts, thresholds, models, training budgets and main-result/ablation figures when available. The schematic above is conceptual; prediction visualizations must show measured rollout errors rather than hand-drawn favorable trajectories.
- Literature queue: PlayWorld, GROW2, CMGMP, HiDex, Manipulation with Shared Grasping, and an appropriate dexterous-hand reference. These names are not currently used to support claims; verify exact primary papers before adding them. No blanket statement about a missing capability in all SOTA methods is justified by this preliminary survey.
- Writing standard: `skills/embodied-ai-paper-writer/SKILL.md` and its abstract/introduction, method/related-work, experiments/results, closing and flow playbooks. Preserve the supplied title and contribution structure. For subsequent LaTeX paragraph revisions, also follow `robotics-paper-editing` and retain originals as comments. Run the skill's applicable audit after typesetting; compress to five pages without weakening assumptions, dropping negative evidence or fabricating completion.
- **Phase 3.10 evidence map (22:24).** Offline ranking (Gate B, not met): RESULTS_310 §4, paper §5.2. Closed-loop development (Gate C, not promoted, recorded before any holdout number was read, commit 840bc10b): RESULTS §2, §7, paper §5.1 and Table 1. Holdout (Gate D, tie): RESULTS §9, paper §5.1. Coverage and shadow-audit failure decomposition: RESULTS §5, §8, paper §5.3. World-model accuracy (no-motion comparison): RESULTS §6 (not in the five-page text for space). Every number in the LaTeX sources comes from generated macros (scripts/v310/nums310.py, tables310.py, figs310.py); none is typed by hand except the hull-geometry comparison (48 vs. 32 of 121, Phase 3.8) and the restore-noise count (14 of 64, RESULTS §1.3).
- Audits (22:24): `audit_conventions.sh` reports one R14 hit (a commented original placeholder in abstract.tex, not rendered) and one R16 hit ("36-cell generator", a benchmark term, not a table reference); `page_audit.sh --limit 5` reports 6 pages but misses the unnumbered References heading (its regex expects a section number); by inspection the main text ends on page 5 and the references occupy page 6.
- **Overnight evidence (2026-11-17, post-hoc, after the holdout; RESULTS_310 §11–§18).** In-domain vs OOD breakdown §13 (no learned component gains or loses on one split); two-tip diagnosis §15 (in the paper, §5.3); screening arms k4 / m48 / ws / tip §12, §16, §18 (no promotion); L1 corrected-geometry fine-tune §14 (offline gate not met); table-edge flip §17 (new primitive; in closed loop fewer objects lost, success unchanged; in the paper only as a sentence in the Proposal Coverage limitation, development data). Exploratory confirmations on the untouched FRESHFACE310 and EDGEFRESH310 sets are running and are not in the paper text.

