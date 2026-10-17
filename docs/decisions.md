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
