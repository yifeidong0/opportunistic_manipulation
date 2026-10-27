# Geometry-general contact transfer: one teacher, many students

*Stage report, 2026-10-26/27 (branch contact-redistribution). Authoritative source for the web page; every number comes from runs in results/gct/runs and is reproducible with the commands in §8.*

## 1. Executive verdict

@include[docs/gct/verdict.md]

@video[results/gct/media/reel.mp4](Highlight reel (v4): for each teacher, the demonstration (top left) and up to three student strategies found by the same planner with different contacts; only plans that pass the strict test on at least 3 of 12 held-out starts are shown (the best plan per student over information arms and seeds), and a wall, corner or stop student only if the fixture carries measured force. The bowl now includes the non-prehensile wall strategy; the cylinder and the ball have grasping strategies only (the ball's: the seed-1 jaw plan, 11/12 strict, 12/13 in fresh simulators). Orange outline = where the teacher's object is at the aligned instant; blue = the student's object path and robot force; green = measured fixture force. Held-out success is in each cell's label.)

## 2. Research question

**Hypothesis (falsifiable).** Given only the object-level behaviour of one demonstration — its object pose trajectory V, its per-frame contact-mode signature M and, when measured, its manipulator wrench W — a planner that never uses box faces or task-specific primitives (mesh contact atlas → state-dependent wrench screen → contact-sequence search → physics search) finds strategies for a parallel-jaw arm, with or without a mounted tool and a fixture, whose *object* follows the teacher's object closely (DTW pose error ≤ 3 cm and 20°), and does so more often than the same planner given only the start and goal pose, at equal rollout budget.

**Broader vision (not tested here).** Dexterous behaviour is described by what happens to the object; a simpler robot reproduces that behaviour by redistributing the hand's contacts onto its own effector, a tool, and the environment.

What would falsify it: goal-only plans that match the teacher's trajectory as often as teacher-informed plans (then the trajectory carries no information the planner uses), or teachers for which no student config tracks the trajectory although the motion is physically reachable.

## 3. Current evidence

### 3.1 Starting point: one demonstration, many student strategies

Conclusion: the previous stage showed that one tumble demonstration seeds several student strategies, including an extrinsic pivot against a 5 mm stop. Its planner was box-specific (§3.2 lists what changed). The clip below is the old §3.1 tumble grid re-rendered with the corrected MANO joint order (the earlier teacher halves had scrambled fingers; contacts, forces and object motion were always correct).

@video[results/gct/media/v1_grid_tumble.mp4](DexCanvas 9611 (5.2 cm cube, the thumb loads the far edge and flicks it over) and four student strategies from the previous, box-specific planner, re-rendered with the corrected hand. Far-edge press; push into a 5 mm stop that becomes the pivot (green arrows = measured stop force); flat bar flipped onto its narrow side; far-edge press from task-derived constraints.)

### 3.2 How a strategy is generated (geometry-general method)

Conclusion: every step now works on a triangle mesh and on the object's *current* contact state, so the same code plans for a cube, a cylinder, a concave bowl and a sphere, with a jaw, a grasp, three mounted tools and walls. The pipeline has four modules; the teacher only enters through the reference (V, M, W).

@include[docs/gct/pipeline_svg.md]

**Module 1 — contact representation.** The object is a mesh (concave objects as a convex decomposition: the bowl is 48 coacd parts). Candidates are k-means patches of an area-uniform surface sample, each c_i = (p_i, n_i, T_i) with an outward normal and tangent frame (96 per object). During search the contact moves continuously on the surface: p_c = ProjectSurface(p_i + u t_i1 + v t_i2), so curved surfaces keep the point on the object. The student is described the same way: an *effector atlas* of working faces e = (e_p, e_n) in the TCP frame (closed-jaw tip and four sides, antipodal grasp pairs for the open jaw, the box faces of each mounted tool) plus body points for collision checks.

![Module 1, objects. Every object is a mesh; its contact candidates are 96 k-means patches of an area-uniform surface sample, each with a point, an outward normal and a tangent frame. The same code produces the cube's faces and edges, the cylinder's side and caps, both the inside and the outside of the bowl, and the sphere.](results/gct/fig/m1_atlas.png)

![Module 1, student. The effector is described the same way, in the gripper (TCP) frame: orange arrows are the working faces a contact can use (closed-jaw tip and sides; the blade, hook or rod faces of a mounted tool), grey points are the body checked for collisions. The open-jaw grasp adds antipodal pairs found by casting a ray through the object from each patch.](results/gct/fig/m1_effectors.png)

**Module 2 — state-dependent feasibility.** Keyframes are placed uniformly in motion progress (1 cm, 6° or 0.4 s each), so a 0.3 s flick gets as many keyframes as a long rest. At each keyframe the environment contacts are recomputed from the mesh at the reference pose (hull points within 4 mm of the table or a fixture face) and classified from the reference velocity at that point: separating (no force), sliding (force on the friction-cone edge opposite the slip) or sticking (full pyramid). There is no pivot axis and no support polygon assumed: the support structure is whatever the geometry gives (a cube edge, a cylinder rim, the bowl's rim, the ball's contact point). A linear program per candidate asks whether that contact (unilateral push, or both pads of a grasp), together with these environment contacts, produces the Newton–Euler wrench the reference requires. Two additions over a plain force balance: a **drive condition** — if the object could rest without the robot but the reference moves, the robot's wrench must do positive work along the reference twist (otherwise "no contact" is always feasible for a slow ball spin) — and a reach / collision check of the effector body against table, fixtures and the object at that pose. The LP is a relaxation used as a cheap screen; it does not certify execution.

@include[docs/gct/fig_m2.md]

**Module 3 — contact-mode sequence.** States are {none} ∪ {push(patch, face)} ∪ {grasp(pair)}. A Viterbi pass over the keyframes minimises LP residual + contact force, with a switch cost; switching to a new contact pauses the reference, so it is allowed only where the object is in static equilibrium without the robot (static LP). Penalising the patches already used and re-running gives the top-B diverse sequences; a push-only and a grasp-only sequence are always added. The number of segments is an output of the search, not a parameter.

@include[docs/gct/fig_m3.md]

**Module 4 — continuous optimisation and execution.** Given a sequence, a cross-entropy search (24 samples × 6 iterations, CPU PhysX, start noise ±5 mm / ±2.5°) optimises per segment the surface offset (u, v), the push direction d = R_O(−n + a t1 + b t2), the penetration depth (force), the wrist roll about the contact normal and how far the TCP turns with the object, plus a global time scale, look-ahead and feedback gain. Execution is **contact-anchored reference tracking**: the effector face is placed at X_ref(τ + look-ahead)·c, pressed along d, so the object is driven along the teacher's trajectory through that contact; a lagging object raises the penetration (force); grasp segments follow X_ref(τ)·T_obj_tcp. Each segment re-anchors on the measured pose and hands back to the absolute reference by its end; the reference clock stops during re-approaches and slows when the object lags. The cost is the DTW pose error to the teacher plus final error, failures, and (arm V + M) mode disagreement.

@include[docs/gct/fig_m4.md]

What changed relative to the box-specific planner of the previous stage:

| question about the old implementation | previous stage | this stage |
|---|---|---|
| contact = face id + grid index? | yes, (face, s, h) on 6 box faces | atlas patch (p, n, T) on the mesh + continuous (u, v) projected back onto the surface |
| push direction bound to the 6 face normals? | yes | d = R_O(−n + a t1 + b t2) from the actual contact normal; effector face, wrist roll and approach are separate variables |
| LP pivot from straight box edges? | bounding-box corners | environment contacts recomputed from the mesh at each keyframe; stick / slide / separate from the point velocity |
| contact can move within a phase? | no | the contact is fixed on the object and follows it; (u, v) are continuous; segments switch contacts |
| one push primitive per phase, fixed K? | yes | Viterbi chooses none / push / grasp per keyframe; K is an output |
| contact mode recomputed as the object rotates? | robot / wall / corner flags only | per-frame signature (support stick / slide / pivot / airborne, manipulator, rotation class) for teacher and student |

### 3.3 Five teachers

Conclusion: three DexCanvas demonstrations (measured hand–object contacts and forces) and two human videos (no forces) cover rolling about an edge, a prehensile pick-swing-place, a concave object tipped on its rim, and two full in-hand rotations (a ball, and a puck turned in the fingers, §3.10). The summary figures and the information ablation (§3.6) cover the first four; the puck has its own section.

| teacher | source | object (student uses the same mesh) | what the object does | manipulator wrench W |
|---|---|---|---|---|
| cube tumble | DexCanvas traj_00009611 | 5.2 cm cube, 80 g | rests, is pressed, tumbles 92° about an edge, 5 cm | measured finger normal forces (max 6.6 N) |
| ball spin | human video (30 fps, 11.9 s) | 6.5 cm ball, 250 g | full turn (+363° after loop closure) about the palm normal | Newton–Euler estimate of the tracked motion (≤ 1 × 10⁻³ N m); finger forces unobservable |
| cylinder pick-swing-place | DexCanvas traj_00082452 | 7.1 × 15.1 cm cylinder, 350 g | lifted 15.7 cm, swung 78°, set down upright 16.6 cm away | measured (max 9.4 N) |
| bowl drag and rim tilt | DexCanvas traj_00094789 | 16 cm bowl, 250 g, concave | dragged 5.5 cm, tipped 55° up on its rim, dropped back | measured (up to 131 N in the dataset) |
| puck turn (§3.10) | human video (top view, 23.6 s) | 75 × 45 mm cylinder, 200 g, μ = 0.3 (assumed; "relatively low friction") | one full turn (+380°) about its axis in the fingers, drifting ≈ 4 cm | Newton–Euler estimate of the tracked motion |

@video[results/gct/media/teacher_cyl_lift.mp4](Teacher: cylinder pick-swing-place (DexCanvas 82452), kinematic replay, dataset finger forces, ×0.5.)

@video[results/gct/media/teacher_bowl_tilt.mp4](Teacher: bowl drag and rim tilt (DexCanvas 94789), fingers inside the bowl, ×0.5.)

@video[results/gct/media/teacher_ball_spin.mp4](Teacher: human video of a 360° ball turn. Overlay: fitted ball circle (yellow), tracked orientation (red line), and per-finger contacts **annotated by eye** every 8th frame (T thumb, I index, M middle, R ring, L little; filled green = contact, hollow = uncertain, e.g. a finger at the rim that may be behind the ball). Thumb, index and middle hold the ball almost throughout; the thumb lifts briefly three times; the ring finger touches the lower-left rim in the first 0.8 s and twice later, otherwise it is uncertain; the little finger points away.)

![Ball video: finger contacts annotated by eye on every 8th frame (thin grey lines = keyframes; configs/gct/ball_contacts_annotated.json). Only green intervals enter the teacher reference; grey = uncertain (a finger at the rim that may be behind the ball, or the thumb blurred while it lifts). Monocular video cannot settle the uncertain cases; corrections go into the JSON file.](results/gct/fig/ball_contacts_timeline.png)

::: details How the human video was turned into a reference
- Ball circle: blue segmentation + robust circle fit (median radius 235 px → 0.139 mm per px from the 6.5 cm diameter). No tracking failures in 356 frames.
- Rotation: corner features on the ball surface tracked with optical flow, back-projected onto the sphere (orthographic), Kabsch + RANSAC against keyframes up to 2 s back. The tracker gives +351.5°; a SIFT match between the first and last frame closes the loop at +362.7°, and the 11° deficit is spread over the motion in proportion to the turn rate. Mean tilt of the ball axis 6.7°, peak 27°: mostly, not purely, a rotation about the palm normal.
- The camera looks at a palm facing it, not down at a table. The palm is mapped to the student's table (the spin axis becomes vertical) and the palm is treated as the support in the mode signature. Gravity therefore points differently relative to the support for teacher and student; the video wrench is the gravity-free part [m a, I α].
- Contacts: MediaPipe fingertips are unreliable on this view (hand found in 75 % of frames, handedness flips); the manipulator-contact flag uses skin pixels touching the ball rim instead (median 3 contact arcs).
:::

![Teacher reference of the cube tumble, as the planner sees it: object displacement and rotation, the measured hand force, and the per-frame mode signature (support state, manipulator contact, rotation class). The hand presses the cube for 0.8 s without moving it, then flicks it over in 0.3 s.](results/gct/teachers/cube_tumble/reference.png)

### 3.4 Evaluation: does the student's object behave like the teacher's?

Conclusion: every strategy is scored against the teacher's (retargeted) object behaviour, whichever information the planner was given. The teacher trajectory is rotated about the vertical by the yaw the screen chose and translated to the student's start; both trajectories are aligned by dynamic time warping on the poses, and M and W are compared on the same aligned frames.

| quantity | definition | used as |
|---|---|---|
| V pose error | mean and largest DTW-aligned position (cm) and orientation (deg) error; final pose error | success: mean ≤ 3 cm and ≤ 20°, final ≤ 3 cm and ≤ 15°, no explosion, fall or force above 80 N; *strict* success: also largest error ≤ 5 cm and ≤ 30° (the whole motion, including brief excursions); V score = exp(−e_p/3 cm)·exp(−e_r/30°) |
| M agreement | fraction of aligned frames where support state (airborne / stick / slide / pivot-roll), manipulator contact (on / off) and rotation class (still / vertical / horizontal axis) agree | reported, and a cost term in arm V + M |
| W similarity | cosine between teacher hand wrench and student robot + fixture wrench (force and torque/5 cm), frames where both are ≤ 0.3 N count as agreeing | reported, and a cost term in arm V + M + W |

Held-out evaluation: 12 starts per plan with ±1 cm and ±5° start noise (training used half of that), CPU PhysX.

### 3.5 Results per teacher

@include[docs/gct/results_text.md]

@include[docs/gct/results_headline.md]

@include[docs/gct/results_exec.md]

![Held-out success of every student strategy, per teacher and execution variant (12 starts each). Hollow marker: success under the mean-error criterion; filled marker: strict success (the whole motion within 5 cm and 30°); the line between them is what a plan loses when brief excursions count. Shapes: circle fixed depth, triangle force-regulated, square contact recovery, diamond force-regulated with the long budget. Black stars (v4): the best planner variant per student (physics probe, probe hybrids, YCB tools; tags v2–v11) — for the bowl, closed-jaw pushes with a wall reach 10/12 strict.](results/gct/fig/summary_students.png)

::: details Where the hand touched vs where the students touch (object frame, best four students per teacher)
![](results/gct/fig/redistribution_cube_tumble.png)
![](results/gct/fig/redistribution_ball_spin.png)
![](results/gct/fig/redistribution_cyl_lift.png)
![](results/gct/fig/redistribution_bowl_tilt.png)
:::

@include[docs/gct/results_videos.md]

@include[docs/gct/results_A.md]

### 3.6 Does the teacher's information matter? (goal vs V vs V + M vs V + M + W)

@include[docs/gct/results_B_text.md]

![Information ablation: similarity to the teacher (top) and held-out success (bottom) for the same planner and budget given only the goal, the teacher's object trajectory V, V + contact modes M, and V + M + the teacher's manipulator wrench W. Three students per teacher (jaw, closed-jaw pushes, closed-jaw pushes with a wall), one dot per plan.](results/gct/fig/ablation.png)

@include[docs/gct/results_B.md]

@include[docs/gct/results_B_paired.md]

### 3.7 Human video: wrench from the video vs wrench found by the planner

@include[docs/gct/results_ball_text.md]

@include[docs/gct/results_ball_W.md]

@video[results/gct/media/ball_spin__jaw_table__VMW_s1_fl.mp4](Ball turn from the human video, jaw student, seed 1, video wrench as a target (V + M + W): the best ball plan — the jaw grasps the ball and twists the wrist through the full turn; **11/12 strict** on held-out starts, **12/13 in fresh simulators** (largest rotation error 7–11° on 12 of them). Held-out start re-simulated and strict in the render simulator.)

@video[results/gct/media/ball_spin__jaw_table__VM_s0_fl.mp4](Seed 0, wrench found by the planner (V + M): same grasp-and-twist, 4/12 held-out starts under the mean-error criterion, 0/12 strict (final pose 18–21° off).)

@video[results/gct/media/ball_spin__jaw_table__VMW_s0_fl.mp4](Seed 0 with the video's wrench as a target (V + M + W): 0/12 — the same arm that reaches 11/12 in seed 1; the outcome depends on the seed's search, not on the wrench source.)

### 3.8 Failures and caveats

@include[docs/gct/caveats.md]

### 3.9 Feedback on v3: fixes, a wall strategy for the bowl, none for the cylinder

@include[docs/gct/feedback_v4.md]

### 3.10 A fifth teacher: a puck turned in the fingers (human video)

@include[docs/gct/results_puck_text.md]

@video[results/gct/media/teacher_puck_turn.mp4](Teacher: human video of a puck (75 × 45 mm, 200 g) turned once counter-clockwise by four fingers. Overlay: fitted rim (yellow), the hole used to read the turn (magenta), and the tracked turn angle (red line from 12 o'clock). Contacts are not drawn per frame: from this view a fingertip at the rim may or may not touch it; the header states the user's description (three, sometimes four, of four fingers on the rim).)

@video[results/gct/media/puck_turn__jaw_table__V_s0_p.mp4](Teacher (left) and student (right): jaw on the open table, teacher V, one grasp and a wrist twist through the full +380° turn; 12/12 strict on held-out starts, 14/14 when re-run in fresh simulators (largest error 0.9 cm / 13° on the start shown). Held-out start 2, re-simulated and strict in the render simulator; the plots share the DTW-aligned time axis, the red line is the current frame.)

::: details All 17 puck plans (seed 0, 12 held-out starts per plan; strict = largest error ≤ 5 cm and 30° over the whole motion)
@include[docs/gct/results_puck.md]
:::

## 4. Related work

Conclusion: contact-mode planning (CMGMP), extrinsic dexterity and object-centric transfer from video each exist; the combination tested here — a geometry-general planner that redistributes a dexterous teacher's object behaviour onto a gripper, tools and fixtures, scored by how closely the student's object follows the teacher's — is not in the papers below. The closest threats are marked.

| paper | year | setting | representation | demonstrations | overlap with this stage | limitation for our question | source |
|---|---|---|---|---|---|---|---|
| Chavan-Dafle et al., Extrinsic dexterity: in-hand manipulation with external forces | 2014 | simple gripper + gravity / external contacts | regrasp primitives | no | the capability students borrow from walls | hand-designed primitives, no demonstration | [ICRA 2014](https://personalrobotics.cs.washington.edu/publications/chavandafle2014extrinsic.pdf) |
| **Cheng et al., CMGMP: contact-mode guided motion planning** | 2021 | quasi-static dexterous manipulation in 3D | contact modes + continuous state, mesh objects | no | **module 3 follows its idea (threat on the planner)** | no demonstration; plans to a goal, not along a trajectory | [arXiv 2105.14431](https://arxiv.org/abs/2105.14431) |
| Qin et al., DexMV | 2021 | human video → dexterous hand | hand + object pose | yes | video → robot | same morphology class, kinematic retargeting | [arXiv 2108.05877](https://arxiv.org/abs/2108.05877) |
| Zhou & Held, Learning to grasp the ungraspable with emergent extrinsic dexterity | 2022 | gripper + wall | implicit (RL policy) | no | gripper uses the environment | contact structure implicit, per-task training | [arXiv 2211.01500](https://arxiv.org/abs/2211.01500) |
| Hegeler et al., Teaching contact-rich tasks by constraint extraction | 2023 | visual demo → contact-rich task | contact modes + fitted constraints | yes | close to our V / M extraction | no embodiment change, no wrench | [arXiv 2303.17481](https://arxiv.org/abs/2303.17481) |
| One-shot transfer of long-horizon extrinsic manipulation through contact retargeting (Stanford) | 2024–25 | gripper, extrinsic manipulation | contact constraints, hand-designed pivot primitive | one demo | gripper + environment from one demo (threat) | primitives are hand-designed | [project page](https://tml.stanford.edu/extrinsic-manipulation/) |
| Physics-driven data generation for cross-embodiment contact-rich policies | 2025 | human demo → robot data | physics-refined retargeted trajectories | yes | demo + physics refinement | data generation, no information test | [arXiv 2502.20382](https://arxiv.org/abs/2502.20382) |
| **Li & Brock, From a single demonstration to a general policy for contact-rich manipulation** | 2026 | one demo → multi-step contact-rich tasks | environmental-constraint primitives + transitions | yes | **constraint abstraction of one demo (threat)** | same embodiment | [arXiv 2605.17601](https://arxiv.org/abs/2605.17601) |
| Zhang et al., SCSP: simultaneous contact selection and planning | 2026 | contact-rich manipulation | discrete / continuous contact locations | no | atlas + continuous offset, like modules 1 and 4 | no demonstration | [arXiv 2605.27972](https://arxiv.org/abs/2605.27972) |
| **Contact-anchored retargeting and residual policy learning** | 2026 | human mocap → four robot hands | object-side contact structure + recovered forces | yes | **object-side contacts transfer across morphologies (threat)** | hand-to-hand, no environment or tools | [arXiv 2609.24093](https://arxiv.org/abs/2609.24093) |
| C2Dex: contact-consistent reconstruction and retargeting from monocular video | 2026 | video → dexterous hand | object-side contacts | yes | contacts from a monocular video, like our ball teacher | hand-to-hand | [arXiv 2608.07045](https://arxiv.org/abs/2608.07045) |

Inference (author): the novelty that survives these papers is the *cross-embodiment* direction (hand → jaw + tool + fixture, chosen by one planner) together with a measured test of what the teacher's trajectory adds over the goal. The planner modules themselves are close to CMGMP and SCSP and should be presented as engineering, not as the contribution.

## 5. Alternative methods

Conclusion: the geometry-general planner is now in place; the open choice is how to make plans robust and how to use the teacher beyond a tracking target.

| option | what changes | implementation cost | expected value | risk |
|---|---|---|---|---|
| A. Keep this planner, add force-controlled contact segments (commanded normal force instead of penetration depth) | execution layer | low (days) | high: the depth parameter is the most sensitive one in the CEM | needs force sensing on hardware |
| B. Sliding contacts within a segment (contact trajectory on the surface, rolling contacts) | module 3 states and module 4 parameters | medium (1–2 weeks) | high for the ball and the bowl, where a sticking contact must re-grasp often | larger search space |
| C. Use M and W as hard constraints in the screen (mode-consistent sequences only) instead of costs | modules 2–3 | low | medium: sharper test of H2, fewer wasted rollouts | can exclude valid strategies that redistribute contacts differently |
| D. Learned residual policy on top of the tracked plans | execution | medium-high | medium after A | premature before the plans are robust |
| E. Contact-implicit trajectory optimisation for module 4 | replaces CEM | high | medium | solver dependence, 3D friction |

## 6. Recommended direction

@include[docs/gct/recommendation.md]

## 7. Decisive experiments

@include[docs/gct/experiments.md]

## 8. Action plan

@include[docs/gct/action.md]

## Final quality check

@include[docs/gct/quality.md]
