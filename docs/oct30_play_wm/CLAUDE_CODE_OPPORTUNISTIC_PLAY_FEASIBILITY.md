# Claude Code execution specification — Opportunistic Manipulation via Contact-Guided Play

> **Role:** You are Claude Code running **inside the existing opportunistic-manipulation repository**. Implement and execute a **small, reproducible simulation feasibility study**, and create a **NEW standalone research artifact website**. Do not stop at writing a proposal. Inspect the repo, integrate reusable components, implement code, run smoke tests and experiments within available compute, generate actual figures/videos/results, and report what worked and what failed.
>
> **Non-negotiable:** Reuse the current SAPIEN/ManiSkill and contact/geometry infrastructure where appropriate, but do **not** keep the old goal of selecting an optimal tool/fixture or direct MANO-to-gripper retargeting. If no multifinger teacher data exists, run the teacher-free route first and mark the teacher experiment as **not available** rather than inventing demonstrations. Do not hide failed experiments or fabricate website numbers.

## 0. Scientific objective, boundaries, and what differentiates this from PlayPolicy

**Project working title:** **Opportunistic Manipulation: Contact-Guided Play Across Simple Effectors**.

**Research question.** Given a limited **effector that is externally specified**—a bare parallel-jaw gripper, a YCB box rigidly held by the gripper, or a YCB apple rigidly held by the gripper—can the robot discover and compose contact-rich movements that achieve dexterous object reorientation, as a multifingered hand could, using play-acquired interaction data and model-predictive control (MPC)? How much contact knowledge transfers to a newly introduced effector?

The agent does **not** choose the best effector in these experiments. It must attempt the task with the assigned effector. A table is always present as physical support; a low step is an optional additional environmental constraint in Substage 3. A teacher multifinger-hand trajectory is **never** a motion target for the student. It can only suggest promising **object-centric contact regions/modes** during exploration.

**Inspiration and distinction:**
- PlayPolicy / *Dexterity from Supervised Play* (He et al., arXiv:2610.22340v2): https://arxiv.org/html/2610.22340v2 ; project page https://play-policy.github.io/ . Its pipeline uses human-play behavior cloning, autonomous play, an action-conditioned world model, and play-proposal MPC (with optional distillation).
- **This project instead tests:** (i) **goal-free, contact-transition-driven self-exploration** that can run **without** human or multifinger demonstrations; (ii) multifinger **contact priors only as weak optional guidance**, not motion imitation; (iii) **cross-effector reuse of object/environment interaction dynamics**, represented using contact and geometry; (iv) **externally prescribed simple effectors and optional extrinsic contacts**, rather than dexterous-hand-only manipulation.
- Do not claim novelty merely because the architecture is “play → WM → MPC”; that broad skeleton overlaps PlayPolicy. The scientifically testable difference is **transfer of contact-transition knowledge between incompatible effector geometries**, plus evidence that this knowledge improves exploration efficiency and downstream MPC.

**Only a feasibility study.** No sim-to-real claim, RGB world model, fully general YCB benchmark, high-DOF hand policy, policy distillation, expensive diffusion policy, learned effector-selection agent, PPO, web-hosted backend, LLM API dependence, or whole-repository rewrite. A small state-based neural ensemble and CEM MPC are sufficient. Prefer a functioning end-to-end vertical slice over sophisticated unfinished modules.

**Priority ranking:** P0 simulated interaction and MPC in Substage 1; P1 three effector conditions and shared WM in Substage 2; P2 step/no-step in Substage 3; P3 quantitative transfer and teacher ablations; P4 polished project page consuming measured artifacts. Do not skip P0–P2 to work on P4.

---

## 1. First inspect, then adapt the CURRENT repository

Before changing code:

1. Audit the existing repo: README, installed environment, ManiSkill/SAPIEN version and rendering backend, scene/reset/controller code, robot assets (prefer existing xArm7 + parallel-jaw gripper), contact atlas/mesh-patch tools, `wrench.py`, `planner.py`, `toolchange.py`, `student.py`, any `CRT*` modules, MANO teacher data, old world-model scripts, tests and run scripts. **These file names are examples; identify actual paths.**
2. Write `docs/opportunistic_play/REPO_AUDIT.md` recording reusable code, risky box-only assumptions, available teacher contacts, YCB mesh assets, CPU/GPU availability, reproducible install/runtime commands, and compatibility blockers.
3. Create a separate branch such as `feature/opportunistic-contact-play` if safe. Avoid destructive checkout/reset and do not overwrite earlier experiment outputs. Place new modules under an appropriately named package such as `opportunistic_play/`, keeping adapters to older code at the boundary. Follow the repo's existing packaging conventions if they differ.
4. Use the existing simulation/runtime if functional. If rendering/GPU fails, execute a **CPU/headless state-based** first pass, document limitations, and keep rendering a separate optional path. Do not run expensive simulation on shared HPC login nodes; inspect the available queue/job instructions first.
5. Record a configuration hash, Git commit, simulator version, YCB asset path/checksum, action frequency, solver options, random seeds, GPU/CPU, and physics timestep in every experiment manifest.

**Implementation rule:** initial experiments must be executable from clean CLI invocations, not notebook state or hand-edited ad hoc scene code. Keep physics contact and learning interfaces separate.

---

## 2. Experiment object, scene, and three required substages

### 2.1 Shared task: six-color rigid Rubik's cube on a table

Build a **rigid 6-face cube**, approximately **57 mm edge length** by default. Render its six faces in distinct Rubik-style colors: **white, yellow, red, orange, blue, green**; use consistent opposing pairs (white/yellow, red/orange, blue/green). Add optional 3×3 stickers and dark grid lines for visual recognition, but the physics object is **one rigid body**, not 27 movable puzzle pieces. Save a canonical mapping from cube body-frame axes to face colors. Show at least one image/video verifying that all six faces and goal orientation correspond correctly to this mapping.

Scene: horizontal table, gravity, collision-accurate cube, existing robot and gripper. Set realistic, logged friction/mass/inertia and sensible limits. Use several **predeclared initial cube poses** on the table, with optional small random perturbations. Physical contacts with the table are allowed in every stage because the cube must rest on something. **“No environment constraint” means no added wall/step/fixture**, not no table contact. Do not create hidden clamps or stabilizers on the cube.

Define discrete **face-lineup goals** via target world orientation `R_goal`, specifying e.g. top and front colors. Use feasible rotation classes, not just trivial already-solved scenes:
- **Yaw-90**: same up-facing color, front changes by 90°.
- **Yaw-180**: same up-facing color, front changes by 180°.
- **Face-flip-90**: a side color becomes top, requiring an edge/corner pivot or similar compound interaction.

Important: **Do not quotient the full `SO(3)` orientation error by the cube's 24 rotational symmetries**: the six labeled faces make distinct orientations meaningful. Orientation about a colored face is not identifiable from that face alone, so a goal must include enough face information (e.g. top **and** front), and the simulator state supplies the complete rigid-body pose. Evaluate from held-out initial states and goals unavailable to play.

Use geodesic error `theta = acos(clamp((tr(R_goal^T R) - 1)/2, -1, 1))`, with primary success `theta <= 30°`, secondary stricter threshold `<= 15°`, maintained for at least 0.3 s while cube stays on the table/in reach. Record initial angular error, time to first success, final and best angular error, object displacement, and safety failures. Do not count a dropped or escaped cube as success. Use fixed goal sets and initial-state seeds for matched comparisons.

### 2.2 Effector definitions: prescribed, fixed within each run

`E0: jaw` — bare xArm7/parallel-jaw gripper; gripper aperture can open/close. Robot uses regular collision/IK/PD control.

`E1: box` — a **YCB rigid box** mounted in the gripper, initially prefer **004_sugar_box** if its mesh exists (else select another actual YCB box, log its exact ID). The box is **rigidly attached at a declared transform** to the gripper/tool frame throughout the episode. It is an active collision body that can push, rotate, and lever the cube. The gripper cannot put it down or switch effectors during this study.

`E2: apple` — **YCB 013_apple** or the matching available YCB apple asset, similarly **rigidly attached** with fixed tool-to-hand transform. Use the **actual apple collision geometry**, not a visually apple-shaped sphere while secretly using the box's contact geometry. If the simulator only supports approximate convex hulls, declare this and inspect collision normals and scale.

For held objects, implement the rigid attachment by simulator-supported fixed joint or equivalent **physically consistent** kinematic coupling. Avoid double-collision of tool and holder, tool falling through cube, silently scaling the YCB mesh, changing the cube collision geometry, or granting extra motion DOFs unavailable to the real gripper. Treat held box/apple as **given embodiments**, not as tools the agent chooses. Their mesh, mass, attachment transform and protrusion length are logged.

Use the same robot and as similar as possible a **TCP twist-action interface** across conditions: world- or TCP-frame `delta_xyz` (m), `delta_rot` (axis-angle/rad), and aperture command if available; for held-tool cases aperture is fixed and masked. Each action is passed to the simulator's IK/PD controller and clamped by velocity, force/impulse, joint, reach, and collision limits. Log commanded action and actual executed TCP motion; do not assume commanded motion was realized.

### 2.3 Exact experimental matrix (THREE substages)

| Substage | Added low step? | Assigned effector(s) | Train/evaluate | Main question |
|---|---|---|---|---|
| **1: Minimal feasibility** | No | `jaw` | Goal-free play → state WM → MPC for face lineup | Can simple-jaw/table interaction generate useful reorientation at all? |
| **2: Cross-effector, no fixture** | No | `jaw`, `box`, `apple` separately | Data from each, train **shared** effector-conditioned WM; evaluate in each **in-distribution** effector condition | Does contact/dynamics sharing help compared with separate models? |
| **3: Cross-effector + extrinsic contact** | Both no-step and step-present conditions | `jaw`, `box`, `apple` separately; **3 × 2 = 6 conditions** | Shared WM trained on these conditions; evaluate every **in-distribution** condition, plus matched baselines | Does a low step create distinct contact transitions and improve feasible goal classes? |

The optional **low step** is a fixed tabletop fixture, e.g. height `10–20 mm` (default 15 mm, approximately 0.26 cube widths), with simple logged geometry; begin with one position near the reachable workspace, randomized only within a declared narrow range. Do not place a step in Stage 1 or Stage 2, even as an inactive collider. In Stage 3 the no-step and step-present scenes must be separately labeled and both have **real training data** before being called in-distribution. At most one step is present; no extra walls or bespoke fixtures.

Each run is assigned one effector and one fixture condition. **No action-level effector switching, selection, or optimization.** The *collection dataset* spans effectors; an *execution episode* does not.

---

## 3. Core pipeline: GOAL-FREE PLAY → SHARED WORLD MODEL → GOAL-CONDITIONED MPC

```text
                    OPTIONAL multifinger teacher contacts
                              (soft density prior only)
                                         |
               no-teacher geometry rules | decayed, ablated
                            \            v
                             CONTACT-GUIDED PLAY
                        (one assigned effector at a time)
                acquisition → contact diversity → dynamics diversity
                                         |
                          transition + contact archive
                            /            |             \
                    jaw/none          box/none       apple/none
                                         |
                         SHARED, GEOMETRY-CONDITIONED
                           OBJECT-CENTRIC WORLD MODEL
                                         |
                    Desired cube top/front face orientation
                                         |
                   CEM-MPC: propose → predict → score → execute
                                         |
                         PHYSICS CLOSED-LOOP EVALUATION
                                         |
                 Optional step present: repeat 3 × 2 conditions
```

The world model and autonomous play **never receive the goal**. Only MPC receives the target goal. The trained model must be applied to the actual simulator through closed-loop execution, not used to grade its own imagined rollouts. A successful model-only prediction is **not** task success.

### 3.1 Observation, action and privileged-state policy

Start **state-based**; no RGB, tactile hardware, or image reconstruction. In simulation, collect:

- `cube`: world pose `(p, q)`, world linear/angular velocity, known mass/inertia, 6-color face-axis map.
- `robot`: TCP pose and twist, actual joint state, gripper aperture. For model inputs use primarily TCP kinematics and last 1–3 observed states to avoid encoding robot-specific unnecessary dimensions.
- `effector`: rigid transform `T_TCP^tool`, **geometry descriptor** of the jaw or YCB collision mesh (64–128 sampled surface points with normals, or fixed learned PointNet features), bounding dimensions; optionally an effector ID for an ablation, **not as a replacement for geometry**.
- `environment`: tabletop geometry; step-present bit, step pose and size, local surface normals/relative SDF features. No fixture identity shortcut that obscures its geometry.
- `contacts` at time `t`: cube–gripper/tool, cube–table, cube–step events with approximate world locations, normals, active contact flags, relative velocity, impulses if available. Contact modes may be **noisy inferred labels**. **Never pass ground-truth future contact flags or future collision impulses to MPC**.
- `action`: commanded bounded TCP twist/displacement and aperture command, mask where aperture is fixed.

Represent orientations robustly (unit quaternion or Lie `SO(3)` tangent increment), normalize quaternions after each step, and avoid quaternion sign discontinuities. Store poses in world frame and contact features in a local cube frame so that transferred information does not depend on the cube's initial absolute orientation.

Dataset schema, using portable NPZ/HDF5/Parquet or existing project convention:

```yaml
episode_id: string
seed: integer
substage: 1|2|3
effector_id: jaw|box|apple
fixture: no_step|step
teacher_mode: teacher|no_teacher
controller_frequency_hz: 10
initial_state_id: string
# repeated over time:
state_t: {cube_pose, cube_twist, tcp_pose, tcp_twist, aperture,
          tool_geometry_ref, step_geometry_ref, observed_contacts}
a_t: {tcp_delta, grip_command, mask}
state_t_plus_1: {...}
contact_events: [{pair, position_cube_frame, normal_cube_frame,
                  mode, force_or_impulse_if_available}]
reset_reason: string|null
config_hash: string
```

Keep unnormalized raw states and a versioned preprocessing schema. Require deterministic splitting by **episode IDs and initial-state seeds**, not by individual transitions, to avoid time-adjacent leakage.

---

## 4. How to INFORM goal-free play: novelty in OBJECT-CENTRIC CONTACT TRANSITIONS

**Do not** use arbitrary joint-space noise or robot joint-state novelty as the main exploration policy. A free-space flailing controller should score poorly. Define the meaningful transition descriptor around the manipulated cube, not the robot configuration:

\[
 b_t = (\underbrace{i_t}_{\text{contact pair}},
        \underbrace{p^O_{c,t},n^O_{c,t}}_{\text{where/how on object}},
        \underbrace{m_t}_{\text{contact mode}},
        \underbrace{\Delta p^O_t,\operatorname{Log}(R_t^\top R_{t+\Delta})}_{\text{object response}},
        \underbrace{\tau_t}_{\text{mode transition}}).
\]

Here `i_t` says whether the contact is jaw/tool–cube, table–cube, or step–cube; `p_c^O,n_c^O` are in the **cube body frame**; `m` is one of `none, impact, sticking, sliding, pivoting, rolling, release` (or `unknown` when ambiguous); `tau` is the previous-to-current contact-mode change. This replaces the ambiguous duplicated `p_o` in the sketch. For multiple simultaneous contacts, use **a set of contact records** plus a bounded aggregate histogram; do not collapse everything into a single contact point.

**Operational contact-mode labeling** (start with approximate thresholds, make them config-driven, validate by video and diagnostics):
- `impact`: newly active contact with impulse/normal relative-speed jump.
- `sticking`: persistent contact with low relative tangential speed.
- `sliding`: persistent contact with appreciable tangential speed.
- `pivoting`: dominant rotation about a near-stationary contact/edge.
- `rolling`: sustained rotation with moving contact point and limited local slip.
- `release`: previously active contact pair becomes inactive.
- `unknown`: insufficient confidence; exclude from high-confidence mode-specific coverage.

Do not assert that all six modes are uniquely distinguishable without tactile sensing. Keep the raw kinematic/contact signals and label confidence. Differentiate simultaneous table + tool contact from a one-contact push, and record transitions such as `tool-stick + table-slide → table-pivot → release`. Count **new events**, not every physics frame of a sustained contact.

### 4.1 Intrinsic exploration objective

Use a **bounded, normalized** event-based reward or candidate score:

\[
 r_{\mathrm{play}}
 = w_c r_{\mathrm{coverage}}
 + w_d r_{\mathrm{dynamics}}
 + w_u r_{\mathrm{uncertainty}}
 + w_T(t) r_{\mathrm{teacher}}
 - w_s r_{\mathrm{safety}}.
\]

Recommended first implementation (tune only using *training diagnostics*, not held-out task goals):

| Term | Concrete computation | Critical guard |
|---|---|---|
| Contact coverage `r_c` | bonus for first/rare visits to hashed `(cube surface patch, contact pair, mode, mode-transition)` bins, e.g. `1/sqrt(1+n_bin)` on event change | zero on no-contact frames; saturation prevents one bin farming |
| Dynamics diversity `r_d` | new bins of cube `Δyaw`, `Δpitch`, `Δroll`, translation, angular-speed and direction **conditioned on active contact**; reward net object response | penalize uncontrolled launch/drop; no reward for moving robot alone |
| Epistemic uncertainty `r_u` | **ensemble disagreement** about reachable next cube twist/pose, normalized by calibrated variance, under a candidate **reachable contact action** | clip to avoid high-uncertainty simulator glitches and out-of-workspace actions |
| Teacher prior `r_T` | log-density or kernel similarity of the **cube-frame contact location/normal/mode** to teacher contact events, but **not** teacher hand pose, path, or task goal | soft, reachability filtered, fades to zero; unavailable teacher = 0 |
| Safety `r_s` | joint limit, excessive force/impulse, lost cube, forbidden collision, repeated reset, off-table escape | safety enforcement independent of reward optimization |

Normalize each term by a warm-up distribution (robust running quantiles, clipped), log its contribution, and explicitly compare one objective **with and without** `r_T`. Start with e.g. `w_c=1.0, w_d=1.0, w_u=0.3, w_s=2.0`, but treat as initialization, not literature-validated constants. Teacher may start at `w_T=0.3` and decay linearly to **0** by the halfway point of that effector's allocated play budget. Always log weight schedules, score histograms, and whether the exploration policy actually uses them.

**Important causal requirement:** the uncertainty calculation is derived from the **model trained on data collected so far**, not from simulator ground-truth future outcomes. It may be absent initially, and should be disabled until an ensemble is adequately trained; use coverage/dynamics first. Separate reducible ensemble disagreement from irreducible collision noise by evaluating repeated seeds where possible. Avoid a reward hack that favors permanent near-contact vibration.

### 4.2 Three-stage curriculum (inside EACH substage/effector condition)

1. **Contact acquisition** (e.g. first 20% of data): sample target *surface patches* on the cube, use collision-aware geometric steering to place the TCP or rigid tool near the patch, then short controlled approach motions. Score reaching **stable physical contact**. Free-space moves may be permitted as navigation but get **no novelty reward**. Implement a timeout/fallback if the effector cannot reach the patch.
2. **Contact diversity** (next ~35%): use contact archive/rare-bin sampling to vary cube-face location, normal direction, jaw vs table contact, stick/slide/pivot/release, and contact graph transitions. Retain successful seed action snippets. Maintain a quota on rare and novel contact combinations, rather than simply replaying frequent contacts.
3. **Dynamics diversity** (last ~45%): favor sustained **cube movement under contact**, including yaw, pitch/roll, edge tipping, rotation direction reversals, and compound phases (`push → pivot → settle`). Sample candidate actions using safe contact-focused primitives and short-horizon uncertainty/coverage CEM. Reject explosive disturbances and resets as “diversity”.

Curriculum transitions can also be triggered by logged progress: sufficient stable contact fraction, minimum distinct contact bins, and a nontrivial object-rotation distribution. If stage 1 fails, **do not** proceed to expensive WM training and declare failure as a meaningful diagnostic.

### 4.3 Autonomous play controller: keep it small and general

Implement a **goal-free candidate-selection loop**, not a task-specific expert script and not a policy trained to reach face-lineup targets:

1. Propose `K=32–128` short TCP action sequences of `H=4–8` control ticks from **generic** contact interactions: approach/contact, tangential push, radial push, small twist, lateral sweep, retract/recontact, and bounded random perturbation of archived successful snippets. Those are **unlabeled motion families** and can be used with any effector geometry; use IK/collision checks.
2. Evaluate candidate scores with **current-world-state geometry**, rare contact bins and, once available, **ensemble-predicted** object response/uncertainty. Initially use local geometric contact estimates and a safe randomized selector; optionally simulate a very short prediction with an approximate analytic prior, but **do not use privileged simulator lookahead to select actions** for the headline method.
3. Execute the first `1–3` ticks, observe actual physics contact and cube motion, update the archive, update the ensemble periodically, repeat. Maintain a fraction (e.g. 20%) of safe, uniformly sampled valid contact action sequences to avoid curriculum lock-in.
4. Replay 50% recent and 50% rare-contact/dynamics events when fitting the world model to prevent long periods of static tabletop contact from dominating training. Use explicit rare-event importance balancing and report its effect if it strongly changes results.

The process may use robot/mesh **geometry** to acquire contact; geometry-based steering is not “teacher”, and should remain in both teacher/no-teacher conditions. Do not pretend an MPC optimizer always finds contact-rich action sequences; log free-space fraction, object-motion rate and distinct contact transitions.

### 4.4 Teacher vs NO teacher

**Teacher source:** reuse real recorded MANO/multifinger-hand contact tracks from the existing repository **if they contain credible contact locations, normals and timing/modes**. Convert hand-object contact events to the cube's body frame. The teacher is allowed to suggest **where and how the cube was contacted**, not the full 3D hand trajectory, student gripper joint targets, cube goal state, or imitation loss. If hand contact datasets cover different cube scales, normalize by cube width and rotate into the canonical cube frame. Match teacher episodes by **interaction type**, not by goal orientation.

Filter teacher contact candidates against each student's *reachable* contact surface using simple IK/collision tests. If a teacher hand used an impossible two-sided precision grasp, preserve separately labeled contact events but do not require the jaw to reproduce it. The teacher distribution may have modes inaccessible to apple/box: treat those as **low-priority, not failures in imitation**. Teacher can be a kernel density over surface-patch, normal and contact mode, with small smoothing to avoid memorizing isolated contact points.

**Required teacher-free baseline:** no teacher traces, no `r_T`, no teacher-derived action initialization or teacher-conditioned replay weighting. Use local surface geometry, contact coverage, dynamics diversity, and uncertainty/novelty exploration only. Implement `--teacher none|contact_prior`. **No ANTHROPIC_API_KEY is required**: “agentic rules” means deterministic, locally executable geometry-based rules/curriculum in this feasibility study, not an LLM in the experiment loop.

**Teacher decision:** If the teacher gives no measurable improvement in data efficiency or meaningful contact-transition diversity at matched budgets and seeds, or systematically biases exploration toward unreachable multifinger-specific contacts, **remove it from the recommended pipeline**. A negative result is acceptable and must be shown on the website.

---

## 5. Cross-effector world model: reuse dynamics, adapt contact geometry

### 5.1 Main model design (simple, fast, testable)

Train a shared one-step or short-horizon **ensemble of 5 small residual dynamics networks** (2–4 layer MLPs, width ~256, or lightweight relational set encoder; choose the simplest sufficient model). Predict cube **body-frame pose increment, linear/angular twist**, and optional next contact-mode logits from:

\[
 \hat{x}^{O}_{t+1}=x^{O}_t\oplus
 f_\phi(\text{relative TCP/cube state}, a_t,
 \text{effector surface geometry},
 \text{table/step geometry},
 \text{observed contact features/history}).
\]

**Physical representation:**
- A 64–128 point/normals geometry descriptor or cached mesh embedding **for each actual tool/collision shape**, transformed to cube-local coordinates; avoid a model whose only tool information is `tool_id`.
- Relative TCP–cube pose/twist, tool–cube proximity/SDF and contact candidate nearest-surface points; table/step–cube proximity and normals.
- A small **set of contact tokens** for currently observed interacting pairs, with point, normal, mode and relative speed; zero-padding plus masks for variable contacts. For future rollouts, derive proximity from **predicted geometry** and autoregressively predict contact mode/state; no simulator contact-oracle calls during planning.
- Residual outputs on a short horizon (predict displacement/twist rather than absolute coordinates). Optionally include a rigid-body free-flight/gravity prior, but do not **cheat** by using the full SAPIEN forward simulator at MPC time.

Train with `L = λ_p ||p̂-p||_1 + λ_R d_SO(3)(R̂,R) + λ_v ||v̂-v||_1 + λ_ω ||ω̂-ω||_1 + λ_c CE(contact_mode)`, tuning scales so orientation is not swamped by position. Use a mixture of **one-step** and **unrolled 5/10/15-step** losses; train on episode-separated train/validation partitions. Report held-out rollout errors **on real physics trajectories**, by `effector × fixture × contact_mode` and separately for no-contact segments. Check teacher on/off does not alter the target task information passed into the model.

The cross-effector claim is **not** “all tools share the same actuator dynamics”. They share target cube physics and transferable contact-response structure while **geometry-specific local effects remain distinct**. Fine-tuning on new tool data is permitted and expected.

**Data and model baseline set:**

- `WM-separate`: one model per effector/fixture condition, trained **only** on that condition's data.
- `WM-shared`: one shared model trained on pooled condition data, geometry-conditioned, with equal **per-condition** sampling weights to prevent source-effector dominance.
- `WM-shared-ID` (diagnostic): geometry plus one-hot effector ID; tests whether explicit ID helps or lets the model ignore geometry.
- `WM-shared-no-contact` (ablation): same capacity and training budget with contact tokens/transition features removed; geometric positions/actions retained.
- `WM-persistence`: constant-velocity or no-motion baseline; run to ensure nontrivial prediction.

Start with Stage 1 `WM-separate(jaw)` and only enable pooled training when Stage 2 data are valid. Do **not** compare shared with three times as much target-effector data against separate as if it were a matched-data test: distinguish **total multisource training data** from **new-effector interactions**.

### 5.2 Transfer from one effector's play to another — key hypothesis

Run one focused source→target transfer curve before generalizing:

**Source `jaw` → target `apple`**, with `jaw` → `box` as a secondary replication if resources allow.

1. Collect a fixed source-only dataset `D_jaw` under the **same no-step geometry and goal-free play rules**. Pretrain geometry-conditioned shared WM on `D_jaw`.
2. Introduce the apple **as assigned externally**. Run exploration initialized from source contact archive as **semantic bins / cube-surface coverage + dynamics bins**, not source joint/TCP trajectories. The archive suggests still-unexplored cube contacts; use **apple geometry** to generate its own feasible actions. For model uncertainty, score actions with the pre-trained ensemble but calibrate or bound OOD uncertainty: a previously unseen effector is not automatically well modeled.
3. Update WM with `n` real apple play interactions at `n ∈ {0, 2k, 5k, 10k, 20k}` (or smaller logged fractions if compute-constrained), while preserving a balanced source replay set. The `n=0` case is a **zero-shot diagnostic only**, not an in-distribution success claim.
4. Compare against **scratch apple play + scratch apple WM** using exactly `n` apple interactions and matched optimizer/wall-clock and CEM budgets; also compare `pretrain jaw WM + apple play without transferred archive` to separate **WM transfer** from **exploration-curriculum transfer**. If possible include `archive transfer + scratch apple WM` to isolate exploration transfer.
5. The moment `n>0`, target apple is **in-distribution with respect to its own collected data**. At test time use only the apple as effector, with its own collision geometry and no tool switching.
6. Select source/target train/eval seeds before running; freeze evaluation seeds/goals; count unsuccessful contacts and resets in interaction budget. Report **both total interaction frames** (`|D_jaw| + n`) **and target-effector interaction frames** (`n`), plus pretraining compute. Never imply source data were free.

Formal exploration acquisition can prioritize:

\[
 a^*=\arg\max_{a\in\mathcal A_{\rm feasible}(e_{\rm new})}
 \Big[\eta_U U_\phi(s,a,e_{\rm new})
      +\eta_N N_{\rm contact}(b)
      +\eta_T p_T(c)\Big]
\]

where teacher prior is **optional** and absent under teacher-free transfer; `A_feasible` is computed using the actual new geometry, not copied source robot actions. Coverage transfer counts **shared cube/environment contact semantics**, not exact robot joint states.

**Primary transfer metric:** the number of **target-effector physics interactions** needed to achieve the same fixed **simulator-evaluated MPC success threshold**:

\[
 N_{\rm apple}^{\rm transfer}(q)
 \quad\mathrm{vs.}\quad
 N_{\rm apple}^{\rm scratch}(q),
\]

for a prespecified feasible threshold `q` (e.g. `40% SR@30°` on the defined held-out goal set; if neither method reaches it, report censored curves, AUC and confidence intervals rather than assigning a finite number). Also report **total** data cost and curves in WM angular prediction error and contact-transition coverage. More efficient *apple* exploration is evidence of partial transfer, **not** proof of lower total lifetime robot interaction without accounting for jaw training.

---

## 6. MPC — goal introduced ONLY here

Implement receding-horizon **CEM-MPC** using the learned ensemble. A practical starting configuration:

```yaml
control_hz: 10
planning_horizon_actions: 15        # ~1.5 s; adjust if physics/controller requires
execute_prefix_actions: 2           # observe real state then replan
cem_candidates: 128
cem_elites: 16
cem_iterations: 4
max_episode_actions: 150            # 15 s goal attempt, adjust if too short
seeds_per_condition_pilot: 10
seeds_per_condition_final: 30       # feasibility only, report actual N
```

Seed CEM candidates from (i) safe short contact-action snippets discovered in goal-free play, (ii) geometry-feasible newly sampled contact actions, (iii) Gaussian perturbations of the previous MPC solution. **Do not** seed candidate plans with held-out successful goals or teacher hand trajectories. In every condition use matched proposal counts, planning horizon, wall-clock/GPU budget and termination rules. Use a common bounded action representation; mask gripper aperture for the box/apple.

Cost to MINIMIZE, using the teacher-free trained model or teacher-guided trained model according to experiment:

\[
 J=\min_{k\le H}\{w_R d_{SO(3)}(\hat R_{t+k},R_g)
 +w_p\,\mathrm{out\_of\_workspace}(\hat p_{t+k})\}
 + w_a\sum_j\|a_j\|^2
 +w_{risk}\,\mathrm{predicted\_unsafe}
 +w_U\,\mathrm{ensemble\_uncertainty}.
\]

One can use terminal error as well, but if using `min_k`, truncate or replan to actually **reach and hold** that predicted orientation; do not give credit solely because a transient imaginary state touched the target. **Important for multi-contact reorientation:** yaw and face flips may require temporary *increases* in orientation error. Do not require monotonic goal progress or pre-script the solution. If the initial 1.5 s horizon is too myopic, perform a controlled horizon/proposal ablation (e.g. 15 vs 30 actions with equal compute reported), use contact-rich archived chunks as temporally extended proposals, and log whether failure is from the WM or CEM search rather than declaring the physical task impossible. Penalize predicted drop, table penetration, unsafe force, leaving workspace, and excessive action changes. In the actual simulator, terminate on safety violation irrespective of what the model predicts. Use uncertainty as **risk aversion for goal-directed MPC**, even when it is an **exploration bonus** for play.

**Closed-loop evaluation** is strictly:

`observe REAL simulator state -> CEM over LEARNED model -> execute short action prefix in REAL simulator -> observe -> repeat`.

Do not replace learned rollouts with calls to the actual SAPIEN dynamics in the headline MPC. An `oracle-simulator-MPC` or short manually checked physics control sequence may be used **only as a separately labeled diagnostic upper bound** for physical reachability. An analytic geometry-based or hand-written push/flip demonstration must never be placed into the training/evaluation play dataset if it uses target-face knowledge.

Before claiming that an approach failed to discover a task, distinguish:
1. mechanically unreachable under current collision constraints;
2. reachable but contact acquisition fails;
3. contact exploration reaches it but model is inaccurate;
4. model predicts it accurately but CEM proposals are insufficient;
5. CEM predicts success but physics execution fails (model exploitation).

Record **predicted vs actual trajectories** and contact-mode switches for each representative success/failure.

---

## 7. Required ablations, budgets, and metrics

### 7.1 Minimum controlled comparisons

| ID | Comparison | Why necessary |
|---|---|---|
| A0 | Valid contact-targeted play vs joint-space random walk | Rule out free-space movement artifact |
| A1 | Goal-free geometry + contact/dynamics/uncertainty curriculum **without teacher** | Strong default method |
| A2 | Identical A1 **with teacher contact prior** | Measure optional teacher utility |
| A3 | Coverage+dynamics vs coverage+dynamics+uncertainty | Is uncertainty worth complexity? |
| A4 | Shared contact-conditioned WM vs separate WMs | Is pooled learning useful at in-distribution effectors? |
| A5 | Shared contact-conditioned WM vs shared no-contact WM | Does contact representation matter? |
| A6 | `jaw → apple` pretrain/transfer vs apple scratch, at matched apple interaction budgets | **Primary transfer experiment** |
| A7 | Transfer WM only vs transfer contact curriculum only vs both | Where does any gain originate? |
| A8 | Same effector with/without fixed low step | Does an environmental constraint enable new motions? |

**Budget discipline:** Start with `1k–3k` control-action debug data per condition, then `10k` action moderate runs, and expand to `20k` only if early results are informative. For each algorithm compare **at identical per-effector action steps** and count resets, no-contact moves and failed trials. Source-data pretraining is separately accounted for. Fix seeds and split: at least 3 training seeds for any confirmed claim if compute permits; 10 pilot evaluation episodes and **30 or more held-out evaluation trials** per condition when reporting rates. If only 10 evaluations run, report an exploratory rate with binomial uncertainty; do not claim statistical significance.

Substage 1 must be **end-to-end** before Substage 2; Stage 2 must demonstrate physically different box/apple contacts before Stage 3. In Stage 3 train pooled data from **all six** `effector × fixture` conditions for in-distribution evaluation; do not label a held-out fixture geometry as in-distribution merely because a bit exists in the input.

### 7.2 Metrics to produce from actual physics logs

**Interaction & diversity:** % real contact time; % free-space actions; distinct object-face patch × contact pair × contact-mode bins; transitions between modes including multiple simultaneous contacts; contact archive occupancy curves; distinct angular displacement direction/magnitude bins; total physically realized cube rotation per 1k actions; stable pivots/edge tips; drop/escape/collision rate; sim-physics interactions and wall-clock.

**World model:** held-out 1-, 5-, 10-, 15-step mean/median angular error in degrees, position error in cm, twist error, contact-mode confusion matrix, ensemble calibration (binned predicted vs observed errors), metrics stratified by effector/fixture/contact class, and both one-step and rollout plots.

**MPC:** `SR@30°` / `SR@15°` with Wilson 95% CI, by yaw-90/yaw-180/flip-90, median final/best angular error, time/actions to reach target, success by teacher prior and effector, representative videos of successes/failures, predicted-vs-observed divergence, planner runtime, and uncertainty along selected plans.

**Transfer:** sample-efficiency curve vs **new-effector** interactions and vs **total source+target** interactions; `N_transfer(q)` vs `N_scratch(q)` only if `q` reached; otherwise area under learning curve with bootstrap CI; contribution of source contact archive separately from source WM initialization; contact generalization vs geometry-specific adaptation.

**Ablations must be actually run**; if resource limits prevent one, mark `NOT RUN`, not estimated or simulated metrics on the website. Save `metrics.json` and per-run seeds with raw episode pointers. For rates include numerator/denominator; no “85% success” with missing N.

### 7.3 Stop/go decisions: test feasibility, not a predetermined win

- **Gate G0 — physics/controller:** cube and actual rigid held tools collide correctly; robot can approach cube, create a meaningful sustained contact and move it safely. At least one repeatable nontrivial rotation can be demonstrated using diagnostic simple geometric motions or oracle planning; not part of learning data.
- **Gate G1 — autonomous exploration:** contact-biased play beats joint random walk in *useful object-centric contact-transition bins per 1k actions*, and is not dominated by free-space action or repeated shaking/dropping.
- **Gate G2 — learned planning:** the learned-WM MPC causes real cube orientation progress and outperforms open-loop/no-model/random candidate execution at matched action budget on **at least one nontrivial task group**. If impossible, show why using contact/WM diagnostics rather than hiding it.
- **Gate G3 — multi-effector:** three genuinely different contact geometries have valid data and nontrivial learned dynamics; report each in-distribution SR whether high or low.
- **Gate G4 — transfer:** pretraining plus archive shows a **measurable reproducible improvement** in apple target-effector sample efficiency over apple scratch at matched new interactions, or we explicitly conclude **transfer not established**.
- **Gate G5 — teacher:** keep teacher prior only if it improves robustly against no-teacher, after including its human/data preparation cost; otherwise recommend the teacher-free variant.

For each gate include a compact paragraph with supporting figures, failure examples and a `PASS / INCONCLUSIVE / FAIL / NOT RUN` outcome. “Inconclusive” is preferred to unjustified positive claims.

---

## 8. Concrete code deliverables and execution order

Implement using existing repo conventions; suggested structure (adjust names, explain deviations):

```text
opportunistic_play/
  configs/
    stage1_jaw.yaml
    stage2_three_effectors.yaml
    stage3_step_factorial.yaml
    ablations.yaml
  envs/
    cube_scene.py              # six-colored single rigid cube, table, optional step
    effectors.py               # jaw, attached YCB box, attached YCB apple
    robot_controller.py        # common bounded action and IK/PD wrapper
  contacts/
    extract.py                 # physical contacts and mode estimates
    archive.py                 # object-centric bins, novelty, phase transitions
    teacher_prior.py           # optional soft contact density; no trajectory transfer
  play/
    curriculum.py              # acquisition/diversity/dynamics progression
    candidate_generator.py     # geometry-safe contact-centric proposals
    collector.py               # autonomous goal-free data loop
  models/
    geometry.py                # collision point normals / transforms / features
    ensemble_world_model.py
    trainer.py
  planning/
    cem_mpc.py
    evaluation.py              # REAL simulator closed-loop outcomes
  transfer/
    sample_efficiency.py       # source→target, matched n
  reporting/
    aggregate.py               # JSON and plots from *real* logged runs
    render_videos.py           # face colors, contacts, rollout overlays
  cli.py                       # executable subcommands below
  tests/
    test_cube_face_map.py
    test_attached_tool_collision.py
    test_contact_bins.py
    test_teacher_removed.py
    test_world_model_no_future_contact_leak.py
    test_eval_no_goal_leak_into_play.py
    test_mpc_physics_vs_predicted.py
    test_seed_and_split_reproducibility.py

docs/opportunistic_play/
  REPO_AUDIT.md
  METHOD.md
  EXPERIMENT_MATRIX.md
  RUN_LOG.md
  RESULTS.md
  FAILURES.md

artifacts/opportunistic-play/
  index.html
  styles.css
  script.js                  # or compact Vite/React app if repo already uses it
  assets/
    pipeline.svg
    renders/
    videos/
    figures/
  data/
    metrics.json             # generated by reporting/aggregate.py, not hand-edited
    runs.json
  README.md                  # run a local static server and/or GitHub Pages deploy
```

**Use a working CLI with commands along these lines** (adapt flags if required but update docs/tests exactly):

```bash
python -m opportunistic_play.cli inspect
python -m opportunistic_play.cli smoke --config opportunistic_play/configs/stage1_jaw.yaml
python -m opportunistic_play.cli collect --config opportunistic_play/configs/stage1_jaw.yaml --teacher none --seed 0 --steps 2000
python -m opportunistic_play.cli train-wm --dataset <real_collected_dataset_dir> --seed 0
python -m opportunistic_play.cli eval-mpc --checkpoint <model_ckpt> --effector jaw --fixture no_step --eval-seeds 10
python -m opportunistic_play.cli stage2 --config opportunistic_play/configs/stage2_three_effectors.yaml --smoke
python -m opportunistic_play.cli stage3 --config opportunistic_play/configs/stage3_step_factorial.yaml --smoke
python -m opportunistic_play.cli transfer --source jaw --target apple --fixture no_step --budgets 0,2000,5000,10000,20000
python -m opportunistic_play.cli aggregate --runs <output_root> --site artifacts/opportunistic-play/data
python -m pytest opportunistic_play/tests -q
```

Ensure CLI commands actually exist and match docs; do not leave pseudocode flags. Replace placeholder checkpoint/dataset values with real generated paths in the final `RUN_LOG.md` and `README.md`.

### Exact implementation sequence

**Phase 0 — audit, environment, and tests:** inspect, select reusable simulator/robot/mesh API, implement canonical cube orientation/color mapping, verify table/step, tool attachments, collision tests and deterministic resets. Save screenshots of jaw/box/apple (and step) before learning. Do not proceed until physical collisions are verified.

**Phase 1 — Stage 1 first:** implement goal-free no-teacher contact play and raw logging; prove actual cube motion/contacts; train small jaw WM; implement CEM MPC and execute a **real simulator** yaw-90/180 and face-flip evaluation. Diagnose failure mode if SR poor. Save first real `RESULTS.md` and videos.

**Phase 2 — Stage 2:** add YCB box and apple tool attachments; collect goal-free data independently under identical rules; train pooled geometry-conditioned WM and three separate baselines; run held-out in-distribution MPC for each effector. Add contact-mode transitions and ensemble disagreement only once simpler baseline works.

**Phase 3 — Stage 3:** add low step, run `3 × 2` factorial, ensure both fixture conditions are trained and tested, compare contact transition structure and task feasibility. No effector switching.

**Phase 4 — transfer and teacher:** conduct `jaw → apple` (and optional `jaw → box`) sample-efficiency curve; ablate source WM vs source archive. If MANO contact data exist and can be validated, run teacher/no-teacher matched budget, teacher-decay analysis and decide whether teacher should remain. If absent, explicitly document the missing source and **do not generate synthetic “teacher” results under that name**.

**Phase 5 — reporting and website:** build figures/videos/JSON directly from completed experiments, include negative outcomes and unfinished cells as such, then create the site described below. Commit isolated changes (if repository policy allows) and give the user commands and exact file paths.

If compute is constrained, **do not silently cut scientific scope**: prioritize a completely working Stage 1 and at least Stage 2's three tool scene/collect/evaluate pipelines, then stage 3 smoke runs. Mark each unexecuted large-budget comparison `NOT RUN` and clearly report what is partial. Limit excessive architecture exploration.

---

## 9. NEW artifact website — visual format inspired by PlayPolicy, original content

**Explicit requirement:** Create **a new**, independently navigable research project page at `artifacts/opportunistic-play/`. Reference for polished presentation and scientific storytelling: https://play-policy.github.io/ . **Do not modify the reference website or clone/copy its text/images/figures/branding.** Preserve its *presentation principles*: impressive hero, top navigation, diagram of pipeline, clear method panels, rendered robot demonstrations, interactive planning explanations, evidence-backed charts, ablation comparisons, and FAQ. The page must describe **this project's unique scientific question**, not retell PlayPolicy.

**Suggested original title/tagline:**

> **Opportunistic Manipulation**
>
> *Learning what simple effectors can do through contact-rich play.*
>
> **Goal-free contact exploration → cross-effector world model → receding-horizon MPC.**

**Desired information architecture (single long-form, mobile-responsive page):**

1. **Hero:** title, 1–2 sentence scientific question, links to local `METHOD.md`/`RESULTS.md` and relevant paper, and a **REAL** representative simulation demo. Render six cube-face colors in the 3D scene. If no video yet, show a clearly labeled *environment preview*, not an invented success demo.
2. **Research question / distinct from PlayPolicy:** simple jaw and given objects are not multifinger hands; teacher contact is optionally used only to orient play; show a concise side-by-side distinction in words/graphics; cite source.
3. **Pipeline diagram:** **contact acquisition → contact/mode/dynamics coverage → shared world model → CEM-MPC**, with the teacher prior as a removable dashed branch and a transfer arrow `jaw` data → `apple`/`box` adaptation.
4. **Interactive three-substage overview:** selector `Stage 1 / Stage 2 / Stage 3`; under each display physically different effector/fixture examples, and honest outcome cards from JSON. No one-page diagram should suggest effector selection at execution.
5. **Six-face cube viewer:** an interactive or smoothly orbiting 3D cube with **white, yellow, red, orange, blue and green faces**, real top/front color labels and reference-target pose overlay. Use existing Three.js if available or self-contained static CSS3D/SVG if not; do not require a paid cloud API or silently download unlicensed assets. At least a true 3D or faithful 3D perspective visualization is needed, not six flat side-by-side squares presented as the actual simulation.
6. **Contact exploration visualization:** object-centric surface bins; contact pairs; color-coded stick/slide/pivot/roll/impact/release transitions; transition graph or matrices; play curriculum phases; comparisons against free-space joint random exploration. Labels must distinguish inferred contact modes from exact physical ground truth.
7. **World-model visualization:** show predicted vs actual colored cube orientation trajectories in an executable rollout, stratified by effector; optionally frame-by-frame slider comparing real and predicted 3D cube poses. Connect controls to actual recorded metrics/data rather than placeholder curves.
8. **MPC illustration:** propose / predict / score / execute with 3–5 **recorded** candidate traces and final selected real executed trajectory, video, and orientation-error plot. If candidate traces were not logged, use a labeled schematic instead of fabricating them.
9. **Results and critical ablations:** actual chart data from generated `metrics.json` with comparison of teacher vs no teacher, shared vs separate, step vs no step, and `jaw → apple` learning curve. The most important figure is **target-effector MPC success vs new-effector physics interactions**, including source pretraining cost.
10. **Failures and limitations:** examples of geometry-dependent dynamics, MPC exploiting WM uncertainty, apple rolling/slipping, inaccessible teacher contact modes, step-specific behavior, simulator-only limits and missing experiments. Explicitly say if teacher guidance hurts.
11. **Reproduce / citation / references:** exact run commands, dataset/checkpoint paths (within repo), Git revision, simulator and scene configuration; cite PlayPolicy, YCB object/model set, and any other real source used. Add a note that results are *feasibility tests* and do not establish sim-to-real transfer.

**Design:** white/near-white or charcoal editorial scientific style with one muted accent color, readable typography, large demo media, clean diagrams, responsive nav, excellent spacing and legible axes. Could use a lightweight animation of three effectors contacting the same cube, but visually distinguish **rendered scene** vs **measured outcome**. Use accessible alt text and caption every video/plot with actual effector/fixture/seed and whether it is prediction or real physics. Avoid brittle external CDNs, no nonfunctioning buttons/links, and test mobile + desktop.

**Data contract:** the website loads `data/metrics.json` and available media from local generated files. An unfinished cell displays **“Not run”** or **“Insufficient data”**. A missing chart should not render invented example data. A `metrics.json` validator and an HTML/site smoke test should fail on malformed/mislabeled rates, missing media paths, or an unsupported `teacher helped` claim. Scripted screenshots of actual 3D simulation must verify the face-color mapping.

**Publication:** a locally previewable static site, preferably deployable as GitHub Pages if the repo supports it. **Do not push/deploy externally without explicit permission.** Provide a local preview command and, if applicable, a separate deploy procedure in site `README.md`.

---

## 10. Mandatory failure checks and honest final report

Before wrapping up, verify:

- Cube is one rigid body, **six distinct rendered face colors**, correct face-axis/target orientation relation; world orientation metric does not discard labeled-face orientation.
- Held box/apple are genuinely **rigidly attached**, contact physically at the actual YCB shape, do not fall or interpenetrate, and each episode has only one assigned effector.
- Stage 1 and 2 contain no additional fixed step; Stage 3 contains precisely both step-present and no-step datasets; every **in-distribution** test condition appears in the training distribution.
- Exploration has **no goal state/reward**. Contact event novelty is object-centric; pure free-space actions cannot accumulate novelty merely by moving the arm.
- Teacher contact prior is optional, weak and decays; no direct hand-to-gripper trajectory copying, no use of teacher's goal as a cue, and no mandatory Claude API.
- WM predictions and planning do not use future simulator contacts, step outcomes, goal labels, or actual next state; only evaluation obtains the true physics trajectory.
- Transfer figures distinguish new-effector interactions from source+target total interactions, and do not mislabel zero-shot OOD evaluation as in-distribution.
- Physical simulator—not WM-only fantasy—determines MPC success. Include raw numbers with denominators and uncertainty where sample sizes permit.
- Website is new, independently served, with links that work, genuine generated scientific assets, and no fabricated results.

Write final `docs/opportunistic_play/RESULTS.md` with:

1. **Executive summary** (what worked / did not / unclear), stages actually completed, and most informative metric.
2. **Reproducibility**: actual command sequence executed, environment details, config and seeds, compute budget, raw data/checkpoint/media paths.
3. **Matrix of real results**: every `effector × step` condition and teacher/no-teacher status, model prediction error, `SR@30°`/`SR@15°`, interaction counts, physical failure rate.
4. **Transfer learning curve**: `jaw → apple` vs scratch with target and total interaction budgets; mark target threshold censored if not reached.
5. **Teacher recommendation:** keep or eliminate it with evidence; if no teacher dataset exists, say not evaluated.
6. **Failure analysis / credibility threats**: how to distinguish no-contact, model error, physically impossible goal, and search failure; note that object dynamics depend on tool geometry and contact laws.
7. **Go/no-go recommendation**: whether a broader robotics-paper project is justified, and the **single highest-value next experiment**, not a broad speculative wish list.

**Execution mindset:** Solve the technical task, not the appearance of progress. The project succeeds as a **feasibility test** if it produces a reproducible and revealing result—including a credible failure or a decision to remove the teacher—and an accurate project page. Do not claim the complete scientific hypothesis was proven by a smoke test.

### Source references to review while coding

- He et al., *PlayPolicy: Dexterity from Supervised Play* (arXiv v2, 26 Oct 2026): https://arxiv.org/html/2610.22340v2 ; https://play-policy.github.io/ . Pay particular attention to the distinction between **state coverage and transition coverage**, the action-proposer role, and honest held-out physics evaluation.
- Calli et al., *Benchmarking in Manipulation Research: The YCB Object and Model Set and Benchmarking Protocols*: https://www.ycbbenchmarks.com/ (verify actual mesh/object IDs and local license/asset availability).
- Previous project contact atlas, feasibility LP and geometry-aware robot controller: inspect the **current repository**, do not assume their past results generalize from boxes to apple meshes.

**START NOW:** inspect the repo; write the audit; implement and execute Stage 1 end-to-end; continue Stage 2/3 and ablations as compute permits; produce the new static artifact website with actual experimental assets; finalize results and reproducibility instructions. Do not request additional high-level product decisions for details already fixed in this specification.
