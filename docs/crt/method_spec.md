## Appendix A. Method specification and run inventory

*Written from the code (`src/bdex/crt`, `src/bdex/gct`, `scripts/crt/plan.py`, `plan_toolchange.py`, `perturb.py`) so that the method can be read without it. Numbers are the values used by every v2 / phase-3 run.*

### A.1 Simulation and robot

- **Simulator.** ManiSkill 3.0.1 / SAPIEN 3.0.3, PhysX on the CPU, physics at 500 Hz, control at 20 Hz, 15 solver position iterations. Contact forces are normal forces only (SAPIEN reports no friction impulses).
- **Robot.** xArm7 with the UFACTORY xArm gripper (G1). Action interface: a bounded end-effector delta per 0.05 s control step (≤ 2 cm, ≤ 0.08 rad), plus the jaw command. The usable jaw opening for a grasp is 8.0 cm; the measured maximum is 8.9 cm.
- **Tools.** Tools are mounted rigidly on the TCP (a fixed URDF link standing in for a tool changer), not grasped:
  - spatula: blade 7 cm wide, 8 mm thick, 2.5 cm drop;
  - hook: 20 cm shaft, 6 mm, 1.6 cm tip;
  - rod: 22 cm, 8 mm.
- **Effector atlas.** Every effector exposes faces (point, outward normal) in the TCP frame for contacts, and body points for collision checks. Selection code never reads tool names.
- **Objects** (box geometry; μ is the object's material, combined with the other body by PhysX averaging):

  | object | size | mass | μ |
  |---|---|---|---|
  | box | 13 × 9.5 × 8.5 cm | 0.30 kg | 0.5 |
  | tile | 10 × 7 × 2.4 cm | 0.10 kg | 0.45 |
  | plate | 20 × 15 × 0.8 cm | 0.30 kg | 0.4 |
  | bar | 22 × 2.8 × 2.8 cm | 0.12 kg | 0.45 |
  | ball | sphere, 28 cm diameter | 0.55 kg | 0.5 (rolling resistance: linear damping 0.4, angular 2.0) |

### A.2 Students

A student is an effector plus the fixtures it is given. Fixtures are placed relative to the object's start footprint, with x pointing in the far direction.

| student | effector | student fixtures |
|---|---|---|
| jaw_table | jaw (push and grasp) | none |
| jaw_wall | jaw (push and grasp) | far wall |
| push_table | closed jaw (push only) | none |
| push_stop | closed jaw | 12 mm stop |
| push_stops | closed jaw | two staged 12 mm stops |
| push_wall | closed jaw | far wall |
| push_corner | closed jaw | far wall + side wall |
| push_rails | closed jaw | side rails |
| spatula_table | spatula | none |
| spatula_stop | spatula | 12 mm stop |
| hook_table | hook | none |
| rod_stop | rod | 12 mm stop |
| rod_rails | rod | side rails |

**Fixture geometry**
- *Stop:* 8 mm thick, 30 cm wide, 12 mm tall, 1 mm beyond the far side, standing on the surface the object rests on. On the tile task it is 5 mm tall and lies along the line between the two slots.
- *Second stop:* where the far edge lands after one tip over the first stop.
- *Walls:* 3 cm thick, 16 cm tall.
- *Rails:* 84 cm long, 12 cm tall, 2.5 cm outside the ball's lane on both sides.

**Task fixtures** (stairs, slots, platform, receptacle) are always present.

**Students per task**
- A1 box tip: push_table, push_stop, push_wall, push_corner, spatula_table, spatula_stop, hook_table, rod_stop.
- A2 box flip: the A1 set with push_stops in place of push_wall.
- A3 box turn in the air: push_table, push_stop, push_corner, spatula_stop.
- B tile: jaw_table, push_table, push_stop, spatula_table, spatula_stop, hook_table, rod_stop.
- C plate: jaw_table, push_table, push_stop, spatula_table, hook_table.
- E bar: jaw_table, push_table, spatula_table, hook_table.
- F ball: push_table, push_rails, spatula_table, hook_table, rod_rails, jaw_table.

**Toolbox students (3.10).** These may change effector between actions:
- jaw + spatula;
- jaw + hook;
- jaw + rod;
- jaw + spatula + hook;
- jaw + all three tools;
- jaw + spatula with a stop;
- single-effector controls (jaw only, spatula only), run with the same planner.

### A.3 Goals and starts

**Goals** are an orientation class (a named object axis points up, within 15°) plus a position region. Success is always read from the measured final object state, at rest.
- A1 box tip: the box's −x face up, within 10 cm of the goal point.
- A2 box flip: upside down, within 22 cm.
- A3 box turn in the air: the A1 goal, within 13 cm.
- B tile: upside down, inside the second slot.
- C plate: upside down, on the platform top.
- E bar: upright, inside the receptacle (axis within 1.2 cm of its centre, top below 13 cm).
- F ball: on the landing (centre height ≥ 22.5 cm, x ≥ 5 cm).

**Starts.** A fixed resting pose per task, plus uniform noise:
- CEM: ±0.5 cm and ±2.5° (noise 0.5);
- robust selection and held-out: ±1 cm and ±5° (noise 1.0).

Every noisy start is rejection-sampled to be at least 1 mm clear of every fixture. Robust-selection and held-out seeds are fixed, so every arm of a student gets the same 3 + 12 starts. CEM starts are not paired across arms.

### A.4 Stage 1 — transition search over resting states

**Search.** Breadth-first search over resting object states.
- Depth: 3 actions (tile 4, ball 2). At most 5 000 generated actions.
- A state is keyed by its xy position (1.5 cm grid) and its up and x axes.
- A state is expanded once. Every driving variant (push or grasp) of the motion that first reached it is kept.

**Action primitives.** Object paths are sampled at 50 Hz with min-jerk timing.
- **Tip (pivot).** Rotate over an edge of the support polygon, or over a fixture edge, in each support direction and each world direction.
  - Support comes from dense surface samples within 1.5 mm of the table or a fixture, so leaning states have support.
  - A landing is a rest only if the centre of mass lies inside the support with a margin. Otherwise the tip continues over the next edge: up to three pivots merge into one action, ≤ 182°.
  - Toward a flush wall, the box may tip with its top edge sliding down the wall.
  - Push variant only if the first landing is ≤ 120°; grasp variant if the effector can grasp.
  - Duration: 1.4 s per 90°.
- **Slide.**
  - Toward the goal region: ≤ 16 cm.
  - Toward a nearby fixture: until 3 mm before contact.
  - Off a platform: until a third of the object overhangs.
  - Duration: 1.2 s per 10 cm.
- **Climb (ball).** Roll over a fixture edge ahead, along an interpolated climb path, 3 s.
- **Carry.** Grasping effectors only. Lift until the object, turned to its goal orientation, clears every fixture top by 2 cm (at least 6 cm). Move to the goal pose; 3 s.

Every path is checked for collision with fixtures. The output is every action sequence whose last state satisfies the goal.

**Ranking (where the teacher enters as a prior).**
- *goal:* fewest actions, then shortest path.
- *roles:* edit distance between the abstract action types (pivot / slide / carry) and the teacher's.
- *subgoals:* mean, over the teacher's resting subgoals, of the closest state of the sequence; distance = xy / 3 cm + up-axis angle / 20°.
- *all:* roles + subgoals.
- *constraints* and *physics:* distance of the sequence's pivot and support geometry, in the object frame, to the teacher's motion segments.

### A.5 Stage 2 — contact-role allocation (wrench LP + geometry screen)

**Keyframes.** For each candidate sequence, keyframes are spaced uniformly in motion progress: one unit = 1 cm, 6° or 0.4 s, with 10–60 keyframes.

**LP per keyframe and candidate contact** (a linear program; a relaxation without complementarity):
- **Environment contacts:** dense object points within 4 mm of the table or a fixture face, μ_env 0.5. Each is classified from the planned velocity at that point:
  - separating: no force;
  - sliding: force on the friction-cone edge opposite the slip;
  - sticking: full friction pyramid.
- **Robot contact candidates:**
  - push: a patch of the object's contact atlas × an effector face; unilateral force in a friction pyramid (plus torsional friction for soft pads), normal force ≤ 25 N;
  - grasp: an antipodal pair, ≤ 60 N.
- **Required wrench:** Newton–Euler of the planned motion, m(a − g) and Iα + ω × Iω; torque rows scaled by 1/5 cm.
- **Objective:** minimise the L1 wrench residual + 10⁻³ × the robot force.
- **Drive term:** the robot's wrench must do positive work along the planned twist (a soft constraint whose slack counts in the residual).

**Geometry check.** Rejects contacts the arm cannot reach, and contacts whose effector body would cut through the table, a fixture or the object. It also gives the wrist angle ψ.

**Choosing contacts.**
- A contact is feasible for an action if it is feasible at ≥ 80 % of the action's keyframes.
- Feasible contacts are ranked by mean LP cost; up to 4 per action, at most 2 per effector face.
- The *constraints* and *physics* arms add a bias toward the teacher's line of action and force direction (object frame) to the first 3 slots; the 4th keeps the LP's own best.
- The environment then holds the support / pivot / guide roles the path implies; the robot holds the drive role.

**Choosing sequences.** Go down the ranked list (at most 12 screened) and keep the first k_seq sequences whose every action has a feasible contact. k_seq = 4 by default; 1 in the `_k1` runs.

In the *trajectory* and *all* arms, the teacher's own object path is screened first and takes one of the k_seq slots if feasible.

### A.6 Stage 3 — transition validation

Each action of each kept sequence is run alone in physics, from its planned resting start, with each of its candidate contacts at the nominal parameters.

- **Pass:** end position error < 4 cm, up-axis error < 20°, no explosion or fall.
- **Kept contact:** the first passing contact of each action.
- **Validated sequence:** every action passes.

Validation rollouts count in the budget.

### A.7 Stage 4 — CEM refinement, robust selection, held-out

**Parameters.**
- Global: time scale s (1.5–5), reference lead (0–0.3 s), feedback gain k_fb (0–1.5).
- Per action:
  - contact shift du, dv on the face (±1.5 patch spreads);
  - push-direction tilt a1, a2 (±0.7);
  - press depth (0–2 cm; target force 2 + 1150 × depth N);
  - wrist angle change dψ (±0.8 rad);
  - β (0–1).

**CEM.**
- Population 16, 5 iterations, 4 elites.
- The sequence is a categorical variable. Its prior is proportional to (3 if validated, else 1) / (rank + 1). Each update is 0.6 × elite share + 0.4 × the old prior, with a floor of 0.03.
- Gaussian means and standard deviations per sequence are updated 0.7 new / 0.3 old, with an sd floor of 5 % of the range.
- Iteration 0 includes each candidate's mean.

**Robust selection.** The 5 best samples are run on 3 common noisy starts; the lowest mean cost wins.

**Held-out.** The winner is run on 12 fixed noisy starts. Budget per run: about 80 CEM + 15 robust + 12 held-out rollouts, plus validation (20–36). That is 128–144 rollouts in all, taking 5–14 min with 4 workers.

**Executor (contact-anchored tracking).**
- *Push action:* the effector face is placed at the object-frame contact point and pressed `depth` along the push direction. The reference is the planned object path, evaluated `lead` ahead.
- *Grasp action:* the TCP follows the object path with the jaw closed.
- *Between actions:* the effector releases, retreats above everything and re-approaches.
- *Clock:* the reference clock stops during transitions and slows when the object lags.
- *Re-anchoring:* each action re-anchors on the measured object pose.
- *Force:* force control and recovery are on. A sustained unsafe force is a 4-step mean above 80 N (robot) or 160 N (fixture).

**Cost of one rollout.** J = J_goal + J_risk (+ 0.5 J_contact + 0.3 J_ref in the arms that use them).
- J_goal = goal error (orientation / 15°, distance outside the region / 3 cm) + 3 if the rollout is not a success.
- J_risk = 5 for an explosion or fall, 2 for a sustained unsafe force, + 0.02 × max(0, peak robot force − 60 N).
- J_contact = 3 (1 − role-sequence similarity to the teacher).
- J_ref = DTW pose error to the teacher's object path.
- Physics arms: *wrench* and *transitions* each add 0.5 × 3 × (1 − similarity); *physics* averages the two.

**Success.** Goal reached at rest, no explosion or fall, and no sustained unsafe force. "Goal reached with any force" is reported beside it.

### A.8 Contact-state abstraction (teacher and student, same code)

**Velocity estimator.** One estimator for both sides: Savitzky–Golay over 5 frames (0.20 s for the teacher at 25 Hz, 0.25 s for the student at 20 Hz). Body velocities come from:
- teacher: finger-link forward kinematics;
- student: the TCP;
- the table and fixtures are at rest.

**Contact state (per touching body).**
- *State:* stick, slide (slip > 1.5 cm/s) or roll (no slip while the object rotates > 0.15 rad/s relative to the body).
- *Role:*
  - drive: a moving body doing positive work on the object, or carrying the object along without slip;
  - pivot: the object rotates about a non-slipping contact whose body point is at rest;
  - support: carries ≥ 25 % of the weight;
  - guide: anything else.

**Signatures and phases.** A frame's signature groups the bodies into manipulator (hand / robot / tool), table and each fixture. Phases are runs of one signature.

**Role similarity** = 1 − normalised edit distance between phase sequences, with substitution cost 1 − Jaccard.

**What a teacher provides:**
- the abstract action types;
- resting subgoals;
- phase signatures;
- the object path;
- for the physics arms (`teacher_physics.py`):
  - motion segments with the pivot line in the object frame;
  - make / break events with tilt and centre-of-mass margin;
  - the net manipulator wrench per progress bin;
  - the environment's weight share.

  Because only normal forces are reported, friction is completed by a minimum-norm convention, the same for teacher and student.

### A.9 Tool changes (3.10)

**Stages.** A stage is a maximal run of actions with one effector, and each effector is its own robot model. At the end of a stage the robot lifts off. The object must come to rest by itself within 2 s: |v| < 3 cm/s and |ω| < 0.1 rad/s for 5 control steps. Otherwise the rollout fails with "not_at_rest".

**Hand-over.** The next stage starts with the object at exactly that resting pose and the robot at home. This is the one exception to contact-only motion; drift is measured.

**Choosing the effector per action.** Every action is screened and validated for every effector of the toolbox. The effector per action is chosen by validation cost (1 for a failed action, 0.3 for a forceful one) + 0.5 per change; the best assignments go to the CEM.

**Not simulated.** The rack trip is not simulated; 8 s is added per change.

### A.10 Perturbation protocol (3.9)

The best plan of a finished run is re-run on held-out starts 0–7, paired with its own held-out rollouts. Only the simulated object changes:
- friction ×0.6 / ×1.4: object material set so that the object–table pair scales by the factor;
- mass and inertia ×0.7 / ×1.3;
- start noise ×2 (±2 cm, ±10°);
- every push contact point shifted ±5 mm in its face plane.

Robustness = mean success over the perturbations.

### A.11 Run inventory (results/crt/runs/\<task\>/\<student\>/\<arm\>_s\<seed\>/)

**Main protocol (k_seq 4, untagged): 261 runs, all seed 0.**
- 205 runs: the five v2 information arms (goal, roles, subgoals, trajectory, all) over every student of every task.
- 52 runs: the four physics-teacher arms on the 13 cells that have a success.
- 4 runs: tool-change students.

**Tagged runs**
- `_k1`: 117 runs (k_seq 1, every arm on the 13 cells).
- `_abl_no_search`, `_abl_no_lp`, `_abl_no_val`, `_abl_no_cem`: 8 runs each.
- Tool-change variants: `_full`, `_forced`, `_noswitch`, `_full_forced`, `_full_noswitch`, `_nval4`.
- `perturb.json`: inside 80 runs.
- Smoke tests (`_smoke*`, `_mSmoke*`) are excluded from every table.

**Files per run**
- `search.json`: found and kept sequences, search statistics, teacher prior.
- `validation.json`: one entry per validation rollout.
- `cem.json`: per-iteration costs, sequences, outcomes and contact phases.
- `best.json`: the chosen plan.
- `heldout.json`: per-start outcomes, summary, stage times and rollout counts.
- `best_trace.npz`: the full nominal rollout, used for every video.

**Not run**
- Seeds 1–2 of any main-protocol cell.
- Task D.
- Hardware.

**Videos.** Only the clips linked in this report are rendered; the other runs have a stored trace.
