# Decisions (borrowed-dexterity branch)

Each entry: decision, why, evidence. Dates are 2026-10-17 unless noted.

## D-01 Orphan branch, new package `bdex`
`borrowed-dexterity` has no shared history with `ccom-dev` (user asked for a blank branch). New package `src/bdex/`;
nothing imports the old `opman` package. Reused only: the xArm7 + UFACTORY gripper agent and URDF/meshes (D-02).

## D-02 Robot: xArm7 + UFACTORY xArm Gripper (G1), not Panda
User instruction (lab hardware). Agent ported from ccom-dev (`src/bdex/robots/xarm7_gripper.py`): loop-closed
parallelogram gripper, 4 N·m knuckle limit, PhysX 500 Hz with 50/4 solver iterations. TCP z = approach, y = jaw
closing axis; measured finger envelope: ±16 mm (x), fingertips 2.5 mm beyond the TCP, 89 mm open. Top-down reach ends
near x = +0.10 m (base at x = −0.615), so all task geometry is shifted 0.2 m toward the robot (`tasks.X0`).

## D-03 Tool acquisition is abstracted by a tool changer (v0)
Plan §0: do not optimise acquisition/switching cost in v0. Between stages the held tool returns to its inventory slot
and the next tool is placed between the open jaws at the chosen grasp; the jaws close and the grasp settles physically
(16 control steps, tool held in place only while the jaws close) before anything touches B. The TCP is first raised so
the hanging tool clears the table (pencil grasps hang up to 27 cm). B is never moved by anything but contact.
Grasp drift after settling: 0.6–0.9 mm, 0.2–0.5°.

## D-04 Execution: position-controlled Cartesian lines with per-step IK, joint-space fallback only in free space
pd_joint_pos targets from SAPIEN's pinocchio CLIK, seeded by the previous step. Contact segments are straight lines at
3–4 cm/s. Free-space transit falls back to joint interpolation (several IK seeds) when the straight line leaves the
reachable set. Evidence: straight-line transits through a 90° wrist turn failed IK at TCP z = 0.30 m near the base.

## D-05 One generic planner, three contact modes, geometry only
`affordances/candidates.py`. From the required B motion (SE(2) or SE(3) waypoints from the measured pose):
- **face**: B faces (and sub-patches at ±60 % of their horizontal extent) whose push direction agrees with the motion of
  the contact point; tool faces aligned anti-parallel (TCP stays vertical, so only horizontal faces in the grasp);
  vertical and lateral placement searched for ≥ 4 mm engagement without collision.
- **slot**: opposing parallel faces on B with a closed free length (a groove) are detected from B's boxes; for
  rotations, an upright tool part thinner than the groove is seated and turned about the groove centre (a couple).
- **under**: underside patches of B for lifting; the tool slides in horizontally along B's axes, centred in the free
  gap (arm tracking error is ~3 mm).
Every candidate gets oriented-box collision checks (tool + gripper envelope vs fixtures, B, table) along approach
corridors (drop / over-B / side / slide-in) and swept push paths, plus an IK reachability screen on all waypoints.
The selection code never reads `Tool.family` or `display_name` (unit test `test_renaming_tools_does_not_change_screen`).

## D-06 Corridors keep 6 mm from B on transit segments
Evidence: with 2 mm clearance the hook tip caught B's back edge on the way out (arm sags ~3 mm under load) and
dragged B 11 cm.

## D-07 Retreat backs off along the face normal until a vertical lift is collision-free
Evidence: a spatula retreating straight up while its blade was under the dock shelf hit the shelf at 190 N.

## D-08 Closed-loop stages, budget 3
Plan §4.5. Each attempt re-plans from the measured B pose; retries keep the stage's tool and grasp. Rotations command
a 7° over-rotation to take up tool play in the groove and grasp compliance (without it the blade stalled at 8.5°).

## D-09 Task redesigns driven by physics (honest record)
- SlotExtractAlign: dock moved to y ≈ 0.16 m (the funnel otherwise sat in the extraction corridor); funnel added (an
  environment contact that centres B); dock clearance tightened to 2.5–5 mm and yaw tolerance to 5° after the v0 sweep
  showed most tools could dock B (stage 2 did not discriminate).
- RecessedDialAndSlide: a single-point push (socket or face) mostly *translated* B and jammed a corner in the exit
  opening (B stalled at 30–50°). Redesigned B with a screw-head groove and recess clearance 1.5 mm; rotation is a
  two-sided groove engagement (D-05). Evidence: blade in groove 64°→1.1° without translation; rod in the same groove
  stalls at 22–30°.
- EdgeLiftAndSeat: a plate lifted below vertical falls back when released, so a tool switch between the two stages is
  physically impossible. Kept as a real benchmark property (one continuous contact; stage 1 measured mid-motion at
  the 25° waypoint). The back support leans 15–25° away so that B, once past vertical, rests stably (a vertical
  support blocks the lifting tool near 90°; a short support let B flip over it, 129°). Channel bridges removed: a
  cranked tool's vertical crank cannot pass through B's overhang, so with bridges no tool could lift B.

## D-10 Bare gripper is an effector like any tool
`assets.tools.bare_gripper()`: the closed-finger envelope as a body with no handle; the planner treats all its faces
as functional. Baseline 7 of the plan.

## D-11 No language-model calls yet; StageSpecs are oracle (programmatic)
`ANTHROPIC_API_KEY` is not set in this environment. `stages/schema.py` + `validate()` and `stages/oracle.py` give typed
object-centric requirements with numbers computed from scene geometry; magnitudes are never invented (validator rejects
a force magnitude whose source is a language model). The semantic baseline uses a fixed keyword table over tool display
names (stand-in for "LLM picks a tool by name"), stated as such in results.

## D-12 Offline policy evaluation by lookup on executed options
Every screened-in (tool, grasp, contact-mode) option is executed from the same start state in the sweep, so selection
policies are scored by lookup (success@k under a matched execution budget). Stage 2 starts from the reference state of
a successful stage 1 of the same seed. Learned scorers: leave-one-seed-out (unseen scenes) and leave-one-tool-out
(the scored tool never appears in training: unseen geometry).

## D-13 All experiment jobs run in a memory-capped systemd slice (2026-10-18)
Evidence: the desktop session crashed three times. Kernel logs (`journalctl -b -1 -k`, `-b -2`) show `cicc invoked
oom-killer` at 00:38 and 00:46 (gsplat JIT-compiling its CUDA kernels with ninja using all 20 cores, ~2.9 GB per
`cicc`) and, on 2026-10-17 18:26, memory pressure while 18 simulator sweeps ran. The kernel killed VS Code and Chrome
first (their oom_score_adj is 300, the jobs' 0), and systemd-oomd then killed GNOME session services.
Fix: `scripts/guard/launch.sh` runs each job as a systemd user unit in `bdex.slice` (MemoryHigh 14G / MemoryMax 18G for
all jobs, a per-job MemoryMax, no swap, OOMScoreAdjust=1000, MAX_JOBS=2 for compiles); `scripts/guard/queue.py` caps
parallelism and starts jobs only while MemAvailable > 8 GB. Verified: a job exceeding its cap is killed inside its own
cgroup ("Finished with result: oom-kill") with nothing else affected. Jobs are no longer children of the Claude session.

## D-14 Benchmark v2: everyday objects with real dimensions; crossover scenes (2026-10-18)
`assets/everyday.py`: 16 kitchen / office / living-room objects as compound boxes with real dimensions (tablespoon,
fork, butter knife, wooden spoon, chopstick, offset silicone spatula, cutting board, ruler, credit card, coin, bent
paper clip, pencil, wire coat hanger, key, TV remote). Per-object held region (`handle_half`) maps the canonical grasp
offsets (`tools.tool_grasps`). New grasp modes `tiltNN` (object pitched NN° nose-down in the jaws) because flat
everyday objects have no cranked neck and reaching under furniture is impossible with a vertical wrist.
New generic planner pieces: horizontal "front-entry" corridors (reach in under an overhang), press-and-drag on B's
top face (friction only, no edge), leave-the-tool-in-place (prop) with left tools as obstacles, tool-translates-only
pushes for face contacts, adaptive engagement threshold (thin rulers / cards), 2 mm height scan.

## D-15 CouchPhoneRetrieve is single-stage; the sideways sweep was dropped (2026-10-18)
A straight object entering from the sofa front cannot sweep the phone sideways past a sofa leg: the shaft hits the
leg (the planner and physics agree: tool–fixture forces 37–55 N). People pivot the stick about the sofa edge, which
the translation-only push model cannot express. The scene became a single-stage crossover scene: clearance (2.2–4 cm)
decides what fits, depth (3–11 cm) what reaches, floor friction (0.25 / 0.45 / 0.7) whether press-and-drag can work.
First sweep: press-and-drag with steel/wood/plastic objects (μ ≈ 0.5) pressed at 6–15 N never moved the phone —
consistent with the friction condition μ_tool-B > μ_B-floor (see `affordances/physics.press_feasibility`).

## D-16 PropAndStand: a released flat wedge cannot prop the board (negative result, 2026-10-18)
The butter knife lifts the cutting board to 22° (B rises 1.9 → 4.6 cm), but released in place it topples and the
board falls back. Geometric reason: a prop lying flat must be thicker than the 11–14 mm gap it slid through. Working
props need an object inserted thin and turned on edge (credit card twist) or an environment ledge. Kept in the code as
a tested negative; not part of the benchmark tables.

## D-17 3D Gaussian splatting parked (2026-10-18)
gsplat 1.4.0 JIT-builds its CUDA kernels; the system nvcc (CUDA 11.5) fails on gcc-11 headers (`std_function.h:
parameter packs not expanded`). Needs a conda CUDA toolkit matching torch cu124 (or a prebuilt wheel). Parked per the
sprint priority (video / RL only when they are the bottleneck). The synthetic 96-view capture with poses and depth
(`results/gs/slot_s2`) is ready for when the toolchain is fixed.

## D-18 Physics-aware grounding: transmissible contact force (2026-10-18)
`affordances/physics.py`. Observed failures are dominated by jams/impacts where the controller pushes far harder than
quasi-static friction requires (a 0.2 kg block needs ~1 N), so the model scores each candidate by the contact force
(or groove torque) the grasp can transmit before slipping/twisting/tilting in the pads — soft-finger limits with the
pad and tool friction, 70 N per finger — given the moment arm from grasp to contact, and by its margin to the
quasi-static need from B's mass and friction (oracle parameters). Evaluated as a ranking signal and against observed
"tool turned in the grasp" failures (RESULTS.md).

## D-19 Grounding needs both sides of the tool: grasp transmission AND push stability on B (2026-10-18)
Evidence: ranking online by the grasp-side transmissible force alone (D-18) completed SlotExtractAlign in only 3/6 new
scenes: it chose the thin hook for docking (pushing along its own axis transmits 182 N) but a 12 mm contact lets B spin
(the failure seen in every sweep). Added `candidates.push_stability`: the tool-face width that actually overlaps B's face
along its horizontal tangent, margin = (w/2) / 5 mm (lateral misalignment of the push line: centre-of-mass uncertainty
plus arm tracking). Values: rod 0.8, offset pick 1.0, thin hook 1.2, narrow blade 2.0, wedge 4.0, paddle 4.6–5.0, wide
spatula 7.0. The physics ranking is lexicographic: (grasp margin ≥ 1) + (push margin ≥ 2), push alignment, push
margin, transmissible force, mid-handle grasp. Caveat recorded: this term was added after seeing the online failure,
so the v1 offline numbers are not an independent test; independent tests are fresh online seeds 106–111 and the
procedural-tool sweeps (generated before the term existed).

## D-20 Dimensionless margins; groove couple lever; execution artefact of flipped grasps (2026-10-18)
1. Bug in the physics ranking: it compared log transmissible *capacity* across contact modes, i.e. newtons (face
   pushes) against newton-metres (groove couples). On RecessedDial it therefore preferred face pushes (0–33 % success)
   over groove engagement. Now ranked by the dimensionless margin capacity / need.
2. Groove B side: the seated part transmits the couple with lever ≈ its width / 2; push_margin = (w/2) / 5 mm, the same
   misalignment scale as for pushes (blade 2.0, offset pick 1.0, rod 0.8).
Design data: v1 dial rows (stage-1 options: only the 2 cm blade in the groove succeeds, 33–42 % at rear/middle pencil
grasps; front pencil grasps twist in 92 %). Independent tests: procedural dial sweep (generated before) and fresh
online seeds 112–117.
3. Fresh online seeds 106–111, SlotExtract: the physics ranking failed 2/6 although it chose the same stage-2 option as
   the hand rule; in both, stage 1 had used a *flipped* hook grasp (a tie in the key), after which the tool change and
   transit left the wide spatula turned 178° / 14° in the gripper. Execution artefact (wrist configuration), not contact
   physics; recorded, not tuned away.

## D-21 Two feasibility/execution fixes found by the fresh-seed tests (2026-10-18)
1. Grasp self-collision: the planner checked the gripper against fixtures and B but never against the tool it holds.
   A pencil grasp at the front of the handle puts the handle's tail ~10 cm up into the gripper's palm/knuckles, so the
   tool is shoved sideways when the jaws close — exactly the front pencil grasps that "twisted" in 92 % of RecessedDial
   executions. `candidates.grasp_self_collides` now rejects such grasps for every method (it flags `pencil+34mm` for all
   tools and nothing else).
2. Wrist reset before every tool change: after a flipped (yaw + 180°) grasp the next tool swung 105–178° in the jaws
   during transit (4/4 physics-ranking failures on fresh SlotExtract seeds). The executor now returns to the ready
   configuration in joint space before placing the next tool.
Both apply to all selection methods; fresh seeds 124–129 re-test all of them.

## D-22 The RecessedDial "combined key defect" was the self-collision bug (2026-10-18)
On the procedural sample generated before D-21, every bad pick of the combined physics key on RecessedDial was a
front-of-handle pencil grasp: the grasp-side margin prefers it (shorter lever to the contact) but it is the
self-colliding grasp D-21 now rejects. Re-scoring without those grasps (`eval_physics.py --drop-self-colliding`):
new sample 0.62 (geometry 0.56, hand rule 0.69, oracle 0.88); v1 0.37 (0.47 / 0.42); crossover 0.17 (0.28 / 0.33).
A further sample generated with the D-21 code (seeds 30–39, `results/bench_proc_final`) is the clean test.

## D-23 Insertion precision is part of grasp-dependent transmission (2026-10-18)
CoinTwistLock (3 mm slot, 0.4–0.7 mm half clearance): the butter knife never turned the lid (0 % of its executions)
while the planner ranked it first in 7/12 scenes. Evidence:
1. Verbose rollout: the knife stops 2 mm above its commanded insertion height and the lid does not move; the tool
   presses on the lid (85–99 N on B versus 25–35 N for coin/key that turn it).
2. Free-space measurement (`scripts/measure_tip_error.py`, no contact with B, so independent of task outcomes):
   lateral error of the working tip at the pre-insertion pose is 0.01–0.09 mm for the coin and the key but 0.5–5.6 mm
   for the knife (tip 10–17 cm from the grasp; it also slips up to 5.8 mm in the jaws).
Change: `evaluate_slot` adds `tip_lever` (grasp → lowest point of the part) and
`ins_margin = (half clearance) / (σθ · lever + 0.05 mm)`, σθ = 0.005 rad = 75th percentile of measured tip error /
lever over the 24 placements. The physics ranking counts `ins_margin ≥ 1` like the other two margins. Wide grooves
(RecessedDial, 2.8–6 mm clearance) are almost unaffected. Ablation `physics` vs `physics_noins` in `eval_physics.py`.

## D-24 ShelfTabletStand: an affordance created by the previous stage (2026-10-18)
A tablet lies flat and snug in a shelf bay: rails level with its top, its far edge against the back support. Stage 2
(get under the near edge, turn it up onto the support) has 0/792 feasible contacts at the start; stage 1 must create
the overhang, and the only contact that pulls the tablet toward the robot is pressing on its top (friction:
μ(tool, tablet) > μ(tablet, shelf)). Crossover parameter: shelf friction 0.2 / 0.35 / 0.6. Inventory adds an
eraser (μ 1.0) next to the silicone spatula (1.1) and metal / plastic objects (0.5).
Friction drags slip (B moved 30–60 % of the tool motion), so stage 1 asks for 60 % more than the remaining distance
(min 12 mm per attempt, B's centre kept ≥ 15 mm on the shelf); the sweep builds the stage-2 start state with a
closed loop (`--ref-closed-loop 4`) when no single-shot drag reached the goal. Seed 0 oracle: 3 spatula drags →
2.5 cm overhang; then 50/800 stage-2 contacts feasible; butter knife under the overhang → 123°, leaning: success.

## D-25 RL on the groove-turn bottleneck: execution parameters only, option fixed (2026-10-18)
Cross-entropy policy search (`scripts/rl_groove_turn.py`) over 5 execution parameters of the groove-turn primitive
(over-rotation, engagement depth, offset along the groove, tool-orientation follow fraction, speed), reward from B's
measured yaw only, one execution per episode, tool/grasp fixed to the physics-ranked option per scene. Train seeds
0–11, test seeds 200+ (paired, same options). Rationale: the critique's rule "RL only for clear bottlenecks" —
groove turning is the weakest stage of both slotted tasks. Training curves are noisy because scenes whose option
cannot work (knife, D-23) give zero reward regardless of θ. An ablation resets one learned parameter at a time.
Results (RESULTS 8.4): CoinTwistLock 0.00 → 0.50 (+0.50 [0.31, 0.69], 32 held-out scenes), RecessedDial 0.47 → 0.69
(+0.22 [0.00, 0.41]). Ablation: the coin needs follow 0.92 (cocked, wedging coin), the dial needs over-rotation 10°.

## D-26 Free local language model instead of an API key (2026-10-18)
No Anthropic / OpenAI key is available. The StageSpec agent runs Qwen2.5-7B-Instruct locally (transformers 4.46 +
bitsandbytes nf4 in the `bdex-gs` env, GPU alone, guarded unit; weights in the HF cache, not in the repo). The prompt,
scene description and schema are those of `agent/stagespec_agent.py`; the model's text is parsed and validated with
the same code; one repair round when JSON is invalid or keys are missing; never silently repaired beyond that.
Pipeline split across envs (dump scenes in `opman` → generate in `bdex-gs` → compare / plan in `opman`) so the
simulator is never imported next to CUDA torch. A hosted free endpoint would need a user-created key (not committed).

## D-27 CoinTwistLock stage 2: the robot's own pads count as an effector (2026-10-18)
The bare-gripper option (closed finger pads, μ 2.0, no held object) succeeds 22/22 as press-and-drag on the flush lid,
better than any held object. It stays in every method's option set (as since D-07); reported as a finding, not tuned.
