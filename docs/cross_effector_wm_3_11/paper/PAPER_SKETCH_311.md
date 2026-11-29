# Object Manipulates Object: Opportunistic Manipulation with Held Object via Hierarchical World Model

> Phase 3.11 proposed-method draft · 2026-11-17. The [compiled RSS-format manuscript](main.pdf) has five pages of main text plus one page of references. This readable companion has no fixed pagination. No experiment section or Phase 3.11 performance claims are included. The [Claude execution plan](../CLAUDE_INSTRUCTIONS_311.md) contains the validation protocol and minimum 20-hour research requirement; experiments have not been launched by preparing these documents.

**TL;DR:** Learn geometry-conditioned physical dynamics from cross-tool play at two timescales, then use contact-feedback primitives to plan environmental pivots and support tool/grasp selection when those choices are available.

## Abstract

A robot already holding an object can use it as a temporary end-effector to manipulate another object without placing and regrasping. Such opportunistic manipulation requires reasoning about the combined geometry of the held object, its grasp, the target and environmental supports. Changes of support face are particularly difficult: a useful action may first establish a pivot or an overhang without immediately reducing goal error. We propose a geometry-conditioned hierarchical world-model framework that connects play collection, physical prediction and contact-feedback execution through a shared primitive representation. A graph of short physical transitions and a graph of primitive-conditioned contact transitions guide diverse resets and branching interactions. The resulting data train a tick-level model and a macro model that predicts physical endpoints, durations and contact events, rather than task-success probabilities. A hierarchical planner combines tabletop, low-fixture and table-edge routes, verifies immediate actions and regenerates contacts after each tip. Its predictions also support tool and grasp selection when those choices are available. The central hypothesis is that hierarchy improves manipulation only when the data and executable repertoire cover the required transitions. We specify a coverage-first formulation that separates this requirement from model accuracy and ranking; performance and cross-category transfer remain open empirical questions.


## Introduction

Dexterous manipulation need not be generated entirely by independently actuated fingers. A table can support an object, a low obstacle can constrain sliding, and an edge can expose a surface that is otherwise inaccessible. A robot can also change its effective contact geometry by using an object already held in a simple gripper. These resources offer an alternative to releasing the held object and initiating a new grasping sequence. However, they move part of the control problem from finger coordination to the choice and maintenance of environmental contacts.

Consider a robot holding a household object when another object needs to be turned or moved. It may use either exposed end of the held object to push the target, brace it against a low step, or lift an overhanging portion near a table edge. We call this setting *opportunistic manipulation*: a held object becomes a temporary end-effector without being released. This differs from selecting a purpose-built tool in advance, although a model of these interactions can also support deliberate tool selection. The common requirement is to predict what a particular geometry and grasp can physically accomplish.

Support-face changes expose a limitation of short-horizon planning. Sliding toward a fixture may initially increase pose error but create a pivot for a later rotation. A first tip may reach an intermediate face from which the original tool contact is no longer useful. Similarly, table-edge flipping requires alignment, controlled overhang, contact from below and a supported landing. Accurate predictions of small motions cannot solve these tasks if the planner never proposes the necessary continuation. Conversely, a longer planning horizon is useful only when its predicted transitions correspond to executable interactions.

Our research question is therefore: *can a shared, geometry-conditioned representation of contact primitives connect diverse play to long-horizon physical prediction and executable plans across held objects and grasps?* We propose baseline-anchored hierarchical model-predictive control, BA-H²MPC. The short-horizon controller remains a candidate source; a macro model adds temporally extended alternatives rather than replacing reliable local behavior. Neither model requires a task-success classifier. Goals enter through planning costs over predicted physical states.

The proposed technical contributions are threefold. First, a dual-graph collection mechanism links restorable physical states to primitive-conditioned contact transitions, targeting both broad state coverage and missing transition sequences. Second, a geometry-conditioned hierarchy predicts tick-level motion and the outcome of the actual feedback executor, including variable duration and interruption. Third, a common planning interface integrates table, fixture and table-edge pivots with diverse grasps and multiple tool contact patches. A coverage-first decomposition makes each claim falsifiable: improved prediction cannot substitute for absent actions, and added oracle coverage does not itself establish improved learned control. This paper specifies the method and its assumptions without claiming completed performance validation.

## Related Work

**Extrinsic contact manipulation.** Oller et al. ([Oller et al., 2024](https://arxiv.org/abs/2405.18214)) study non-prehensile manipulation using grasped objects and tactile feedback, planning object poses and forces under contact constraints. Their planar sliding and pivoting results establish that held-object manipulation and contact-mode control are not new in themselves. Our focus is learning geometry-conditioned transitions across tools and grasps, including multi-stage support-face changes. Contact feedback is an execution mechanism in this formulation, not a standalone novelty claim.

**Play and world-model planning.** DINO-WM ([DINO-WM](https://arxiv.org/abs/2411.04983)) learns visual dynamics from offline trajectories and plans toward goal representations without a learned reward model. PlayPolicy ([PlayPolicy](https://arxiv.org/abs/2610.22340)) learns a play policy from human play, uses it to collect world-model data, and reuses it to propose action sequences during planning. We similarly connect collection and planning through a common action representation. Our proposed collector instead uses geometry-parameterized primitives and graph-indexed simulator resets. It requires no human demonstrations, but it explicitly relies on engineered primitives and privileged reset access; it is not prior-free exploration.

**Hierarchical physical prediction.** SkiMo ([SkiMo](https://arxiv.org/abs/2207.07560)) learns skill dynamics for planning in a temporally abstract action space. HWM ([HWM](https://arxiv.org/abs/2604.03208)) connects world models at multiple timescales through shared latent representations, while H-JEPA ([H-JEPA](https://arxiv.org/abs/2610.06805)) learns different abstraction levels for hierarchical prediction and planning. These works motivate temporal abstraction but preclude a novelty claim based on two prediction levels alone. Our proposed distinction is the coupling of transition-directed collection with geometry-conditioned, executor-aligned macro dynamics for environmental contact manipulation. Whether that coupling improves control beyond strong flat planning must be established independently of changes in action coverage.

## Problem Formulation and Hypotheses

Let $T_{AB}$ map coordinates from frame $B$ to frame $A$. A robot holds a tool with transform $T_{GT}\in\mathrm{SE}(3)$ relative to its gripper. This transform is selected before manipulation and remains rigid within an episode. It can vary across episodes. The target state includes pose $T_{WO}$, linear and angular velocity, support geometry and contact measurements; robot joint state and a short contact history complete the planner state $s_t$. The history helps represent contact transients that are not determined by object pose alone. Approximate Markov sufficiency remains a modeling assumption.

Let $c$ denote geometric context: tool and target surfaces, fixture geometry and pose, the finite tabletop, gravity, grasp transform and exposed tool contact patches. Geometry is represented by point sets and local surface descriptors, not instance or category embeddings. A goal $g$ specifies position, orientation or both, with fixed tolerances and a settling requirement. Orientation error uses geodesic distance on $\mathrm{SO}(3)$, minimized over declared object symmetries when appropriate. A support-face change alone does not imply task completion.

A primitive $z=(k,\theta,p)$ selects a family $k$, continuous parameters $\theta$ and a tool patch $p$. Its feedback executor $\pi_z$ produces commands until completion, recovery failure or a budget limit. A macro transition is consequently semi-Markov:
$$
 (s_{t+\tau},\tau,\chi)\sim P^{\pi_z}(\cdot\mid s_t,c,z,b_t),
$$
where $b_t$ is remaining time and $\chi$ contains termination and path/contact descriptors. Duration $\tau$ is measured, not fixed by the primitive label. The goal is to choose an executable sequence that reaches $g$ while controlling time, contact force and object-loss risk.

We distinguish three hypotheses. *Coverage*: an expanded, feedback-executable repertoire reaches useful intermediate support states absent from local pushing alone. *Collection*: prioritizing both physical-state diversity and primitive transitions improves useful data coverage at a fixed interaction budget beyond uniform or scripted primitive-guided collection. *Hierarchy*: predicting these macro transitions improves long-horizon decisions beyond the same tick model, repertoire and executor without macro prediction. The last hypothesis can fail even when the first two hold, for example if macro errors remove useful candidates during ranking.

The setting assumes known simulator geometry and observable contact information during development. Rigid attachment isolates manipulation from grasp retention; it does not establish performance with compliant or slipping grasps. Low fixtures and a reachable physical table edge are distinct environmental resources. An arbitrary workspace boundary cannot serve as a simulated support edge.

## Method

The proposed pipeline uses one primitive interface across collection, prediction and control. Geometry defines feasible grasps, patches and contact parameters. Two graphs select informative physical interactions. A model at each timescale learns the resulting transitions. Hierarchical MPC then selects and executes a bounded portion of a route before observing the scene again. This interface is intended to prevent a macro model from predicting an idealized action different from the one the robot executes.

Table 1 distinguishes the two graphs from the two predictors. Graphs retain evidence and allocate exploration; models predict what will happen under a proposed action. Neither a stored graph connection nor a discrete mode label substitutes for a continuous physical prediction.

| Scale | Collection structure | Learned prediction |
|---|---|---|
| Tick | Restorable states and executed short edges | Next physical state under a control command |
| Macro | Support/contact regimes and primitive transitions | Endpoint, duration and path events under the feedback executor |

*Table 1. The two timescales share physical transition records but serve different roles in collection and prediction. Macro records retain their underlying tick trajectories and measured duration.*

### Geometry, Grasps and Manipulation Patches

Tool and target point sets are encoded in object-local coordinates, together with relative transforms, metric scale and gravity. Local descriptors emphasize the tool patch, target surface and prospective support contact. The entire tool geometry remains available for collision checking. Fixture absence is represented explicitly, but does not remove tabletop geometry or the signed distance to a physical edge. When non-convex geometry matters, collision decomposition must preserve access to hollows and thin insertion regions; collision-aware decomposition provides one relevant approach ([CoACD](https://colin97.github.io/CoACD/)).

Grasp candidates sample approach direction and wrist roll throughout $\mathrm{SO}(3)$. A feasibility filter checks gripper clearance, aperture, contact quality under stated assumptions and arm reachability. Diversity-aware selection retains distinct valid transforms rather than multiple nearly identical high-scoring grasps. The main manipulation model uses rigid attachment after selection; grasp quality estimates are not treated as guarantees of physical grasp stability.

The remaining exposed tool surface is partitioned into candidate contact patches. Disconnected patches are retained, allowing both ends of a held object to be useful. Patch features include local normals, thickness and geometry relative to the gripper. Candidate generation chooses a patch jointly with a primitive and its parameters. No rule branches on a tool name. A grasp that provides favorable leverage at one end may obstruct the other; full-tool swept collision checks resolve this tradeoff before model ranking.

### A Shared Feedback-Executable Repertoire

The repertoire contains repositioning, yaw adjustment, tabletop pivoting, low-fixture pivoting, transport toward a reachable edge and table-edge flipping. Families specify contact mechanisms, not object categories. A table pivot can push an upper edge or acquire a lower surface with a thin patch. A fixture pivot first establishes a target–fixture contact, then applies a moment while monitoring whether the intended pivot persists. Yaw adjustment is also contact-closed: the commanded contact follows the measured rotation about the vertical through the center of mass and releases at a target angle, because a single open-loop push rarely removes a large residual yaw after a tip. Parameters include contact location, approach direction, force target, rotational lead and termination bounds.

Each executor separates navigation, contact acquisition, manipulation, release and settling. After contact, progress follows measured object rotation rather than elapsed reference-trajectory time. Stalls pause advancement; contact loss triggers bounded reacquisition; excessive force or support slip triggers retreat or termination. Navigation consumes a shared budget that is not reset by switching candidates. These rules provide consistent physical semantics for both play labels and execution-time prediction.

Table-edge flipping is a sequence rather than an instantaneous rotation. The planner aligns the target with a reachable edge, transports it until a controlled portion overhangs, retracts the tool to clear the table, acquires contact from below, and rotates the target inward onto a new support face. Because the face that initially faces the table becomes the support after a quarter turn, the alignment step selects which face ends down; a flat target may continue to the opposite face. Alignment near the edge must not push toward it. The executor then releases, verifies settling and considers inward repositioning. Eligibility depends on target extent across the edge, height-to-footprint ratio, accessible overhang and tool clearance. A center-of-mass margin during transport is useful but insufficient to certify dynamic safety during the subsequent lift.

After any tip, support and tool contact candidates are recomputed from the measured intermediate state. A second tip is not obtained by replaying the first action in the original frame. The planner may need another patch, a different pivot axis or renewed transport. Geometric support-face adjacency provides candidate intermediate orientations; physical execution determines whether an edge in that adjacency is attainable. An orientation difference of $180^\circ$ alone does not determine a feasible two-tip route.

### Dual-Graph Play Collection

The physical-state graph $\mathcal{G}_s=(V_s,E_s)$ stores restorable states and executed short transitions. Each node retains its geometric context, root lineage and reset provenance. The primitive graph $\mathcal{G}_m$ aggregates transitions between support/contact regimes, with edges conditioned on primitive parameters and continuous geometric context. Contact labels can be obtained from simulation; empirical transition models are learned from executed edges. Discrete labels are not themselves a learned representation of all contact physics.

Collection alternates short branches and temporally extended primitive executions. A global reset distribution mixes uniform archive sampling with state novelty, under-visited transitions and calibrated uncertainty:
$$
 p(v)=\epsilon p_{\rm unif}(v)+(1-\epsilon)
 \frac{\exp(q(v)/T)}{\sum_{u\in V_s}\exp(q(u)/T)}.
$$
Here $q$ combines normalized coverage and uncertainty priorities, $T$ controls concentration and $\epsilon>0$ preserves broad support. Priorities are bounded so that an irrecoverable or noisy state cannot absorb the budget. Macro-transition scarcity can favor a node whose immediate neighborhood is familiar but whose continuation to another support regime remains poorly observed.

The archive retains all children, not just a locally best child. Roots include ordinary stable poses and validated fixture- or edge-proximal poses. Synthesized intermediate states, such as an edge-standing object, are labeled as privileged resets until an executed path connects them to ordinary starts. Their descendants remain in the same data split. Reset diversity provides access to informative boundaries but does not demonstrate that a deployed controller can reach them.

An archive node is not merged solely because its contact label matches another node. Distances also consider pose, velocity, active patch and support geometry, with separate identities for different physical contexts. The macro graph can pool evidence across geometrically similar transitions while retaining links to their original continuous states. Its transition estimates may be obtained by marginalizing the macro model's contact predictions; a separate task-success model is unnecessary. Initially, observed transition counts provide a conservative proposal prior. As the physical model improves, uncertainty in its conditional transition estimates can guide further branching without turning an unobserved edge into an assumed capability.

Successful transitions seed matched perturbations in contact position, loading and object pose. These perturbations expose the boundaries between sticking and sliding, contact acquisition and loss, or stable release and falling. Failures and non-motion are retained alongside successful rotations. Development-controller states add on-policy coverage, but test states and test goals never enter collection. Sampling targets physical transitions, not an evaluation-task success signal.

Uniform and primitive-guided play are meaningful alternatives to graph guidance. All can share the same executors, parameter ranges and root opportunities. Uniform play samples within this declared action space; scripted play balances and sequences primitive families with parameter variation and random interactions. Graph guidance is useful only if its allocation of a fixed interaction budget adds information beyond these priors. Simulator steps spent on aborted branches and replay validation belong to that budget.

### Geometry-Conditioned Dynamics at Two Timescales

An encoder $e(c,s_t)$ combines global shape with local tool–target–support geometry. A short history $h_t$ includes recent commands and contacts. The tick-level model predicts
$$
 p_1(s_{t+1}\mid s_t,h_t,a_t,e(c,s_t)),
$$
while the macro model predicts
$$
 p_2(s_{t+\tau},\tau,\chi\mid s_t,h_t,z,b_t,e(c,s_t)).
$$
Both are physical dynamics models. Neither consumes a task identifier or predicts task success. Macro conditioning includes executor semantics and stage; a change in those semantics requires compatible training data or a new model version.

Training segments link every macro endpoint to its underlying tick trajectory. Supervision includes position, valid rotation, velocity, contacts, duration and termination. Intermediate descriptors include minimum support margin, contact losses and peak loading, so a safe-looking endpoint cannot hide an unsafe path. Interrupted primitives retain their actual endpoint and interruption label rather than being assigned the endpoint of a hypothetical complete action.

A bootstrap ensemble represents model disagreement. Whole root lineages, rather than adjacent ticks, are the bootstrap and validation units. Calibration separates disagreement from variability observed under repeated physical execution. Where a contact boundary produces multiple possible support faces, a contact-conditioned mixture can represent separate endpoints; their Euclidean average would often be physically meaningless. The initial implementation should establish these semantics before increasing architecture complexity.

Geometry alone does not determine contact dynamics. Mass distribution, friction and compliance must either be supplied as declared physical context, held fixed within a stated domain, or inferred imperfectly from interaction history. Randomizing these properties without representing their uncertainty would make identical geometric inputs support incompatible labels. Likewise, rotating an entire scene is a valid data augmentation only when gravity and support frames transform consistently; arbitrary rotation of point sets is not a physical invariance of tabletop manipulation.

Physical losses are combined with contact and duration terms, with scales fixed on development data. Balanced transition batches prevent rare pivots from disappearing, while a replay mixture retains ordinary translation, yaw and stillness. A consistency diagnostic compares L2 endpoints with L1 predictions over the same executed command sequences. It is not a requirement that L2 imitate an inaccurate long L1 rollout: measured physical outcomes remain the target.

Ranking can be trained only after the candidate set includes useful transitions. Same-root candidate executions provide matched labels for a separate ranking auxiliary, optionally using hindsight training goals. Such an auxiliary must be identified as goal-conditioned supervision; the base model remains goal-independent. A ranking gain on training candidates does not establish improved unseen-state dynamics or control.

### Hierarchical Planning with a Local Baseline

At each decision, geometry and the primitive graph propose route families and continuous parameters. Waypoint inverse kinematics, workspace checks and full-tool swept collision reject infeasible actions. The shortlist preserves route-family diversity and a reserved set of strong local-controller proposals. This baseline anchor reduces the chance that a miscalibrated macro model removes every useful local action, but it does not ensure performance monotonicity.

Macro search rolls out a bounded sequence of L2 transitions. Predicted duration is accumulated explicitly, and route endpoints become intermediate physical targets for local refinement. L1 checks near-term motion and contact risk rather than recursively simulating every tick of a long route. Search may retain preparation actions that temporarily increase final-goal error when the subsequent predicted contact transition justifies them.

Each search branch carries a small set of physical-state hypotheses rather than a single averaged pose when the model predicts alternative contacts. Candidate entry conditions are checked for those hypotheses, and branch expansion stops when remaining time cannot cover acquisition, manipulation and settling. States with high uncertainty can retain a short, informative local action instead of committing to an uncertain long route. This bounded search is an approximation, not a completeness guarantee; its depth and candidate budget are part of the algorithm specification.

For a route $\zeta$ with $K$ primitives, the planner minimizes a common physical objective,
$$
\begin{aligned}
 J(\zeta;g)={}&\mathbb E\left[d_g(s_K)+
 \sum_{j=0}^{K-1}\bigl(\lambda_t\tau_j+\lambda_r r_j\bigr)\right]
 \\
 &+\lambda_u U(\zeta)+\lambda_c C(\zeta),
\end{aligned}
$$
where $d_g$ is pose error, $r_j$ is path risk, $U$ represents calibrated predictive uncertainty and $C$ penalizes poorly supported continuations. Hard collision and force limits remain separate from soft costs. Continuation feasibility is recomputed geometrically at predicted intermediate states; a graph edge alone is insufficient. Uncertainty penalties must not automatically reject every unfamiliar pivot, which would defeat the expanded repertoire.

For joint pose goals, planning first emphasizes orientation and support face, then refines yaw and position while preserving orientation. Hysteresis prevents rapid stage switching. Only the first bounded part of the selected route is executed. Measured contact, rotation and settling then update the state, and the planner regenerates candidates. Macro prediction therefore supports lookahead without committing the robot to an unobserved long open-loop motion.

Episode limits are determined from initial task geometry and a common complexity rule. Repositioning can receive a shorter cap than a task requiring several support transitions. All compared controllers receive the same cap for a given scene, and navigation, recovery and settling consume it. A controller cannot extend its own deadline after failure. This separates the benefit of longer physical opportunity from the benefit of better planning.

### Tool and Grasp Selection

When the held tool and grasp are fixed, the planner optimizes only executable contacts and actions. When selection is allowed, the same predicted physical cost can rank a finite feasible set of tool geometries, grasps and patches. Fixture choices can be included as an explicit additional decision. The candidate sets and selection budget must be declared, since searching more configurations can improve outcomes without improving the model.

A category-specific selector may use development experience for a known target category; a general selector instead conditions on geometry and state. Neither may choose configurations from final-test outcomes. This distinction preserves the opportunistic setting while making deliberate tool selection a downstream use of the same dynamics, rather than a second task-specific success model.

Selection is an outer optimization over available configurations, followed by receding-horizon control with the chosen configuration fixed. It must account for initialization and feasibility costs if those differ between candidates. In the already-held setting, unavailable grasps and tools are simply excluded rather than being treated as actions the robot can take without releasing the object. A single learned model can serve both settings, but their permissible decisions and practical costs remain different.

## Scope, Failure Attribution and Limitations

The framework separates attainable behavior from learned choice. A same-pool simulator planner substitutes simulated outcomes for model predictions while preserving candidates and executor. An expanded-pool simulator search diagnoses missing actions, while a multi-primitive search examines continuations that one-step scoring cannot reveal. None is a universal oracle: finite search, replay variability and privileged simulator access limit its interpretation. Branches evaluated from restored simulator snapshots need not reproduce from a reset, so a route found by search should count only after closed-loop re-execution in a freshly constructed scene. These distinctions matter when a learned planner and simulator ranker fail equally; the result can reflect a limited pool rather than accurate learned dynamics.

The proposed scope remains narrower than general tool use. Geometry and contacts are available in simulation, grasp retention is idealized, and primitive families encode human knowledge. Global resets can generate training states that a real robot cannot initialize safely. Moving toward hardware therefore requires geometry/state estimation, contact sensing, attachment compliance and safe acquisition of comparable transitions. Reorientation and repositioning do not by themselves establish competence in soft-surface retrieval or deformable-object tasks.

There are also specific failure conditions. A low fixture may not provide sufficient support, an object may be too small to overhang safely, or a grasp may occlude every useful patch. An aggregate macro graph can merge states with incompatible continuations. A model can predict endpoints accurately yet rank candidates poorly near a decision boundary. Longer horizons can amplify these errors, and more diverse play can spend its budget on contacts irrelevant to reachable tasks. The hypotheses require evidence that improved coverage becomes better prediction and, ultimately, better measured closed-loop behavior; none of these implications is automatic.

## Conclusion

We propose a hierarchical world-model formulation for opportunistic manipulation that shares geometry-conditioned primitives across play, prediction and execution. Its key design commitment is to establish executable transition coverage before attributing failures to model ranking. Dual-graph collection targets both local physical diversity and missing contact continuations; macro dynamics predicts the outcome of the deployed feedback executor; and MPC combines environmental routes while retaining a strong local candidate source. The resulting framework makes table-edge and repeated-pivot strategies part of learned planning rather than analytic overrides. Whether these mechanisms improve manipulation and cross-category tool selection remains a falsifiable empirical question.

## References

- [Oller et al., 2024](https://arxiv.org/abs/2405.18214)
- [DINO-WM](https://arxiv.org/abs/2411.04983)
- [SkiMo](https://arxiv.org/abs/2207.07560)
- [HWM](https://arxiv.org/abs/2604.03208)
- [H-JEPA](https://arxiv.org/abs/2610.06805)
- [PlayPolicy](https://arxiv.org/abs/2610.22340)
- [CoACD](https://colin97.github.io/CoACD/)

Full bibliographic metadata is maintained in [refs.bib](refs.bib). This Markdown companion follows the LaTeX technical narrative; the PDF is authoritative for RSS layout.
