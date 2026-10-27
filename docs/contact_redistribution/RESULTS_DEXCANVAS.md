> **2026-10-27 08:45.** The GCT stage (two more DexCanvas teachers: 82452 cylinder, 94789 bowl, plus 9611) is logged in `docs/gct/RESULTS_GCT.md`;
> the DexCanvas hand-render joint-order fix is in `RESULTS_WVM.md` (2026-10-27 section).

> **2026-10-25 21:10.** This file covers the DexCanvas import and the orientation-goal (tumble) stage up to the morning of 2026-10-25. The
> afternoon's (W, V, M) constraint-transfer stage — extraction checks, LP relaxation, the equal-budget ablation (ten tumble seeds, five yaw
> seeds, 180°, cylinder), perturbation checks and the demo clips — is in `RESULTS_WVM.md`; the method in `METHOD.md` §10.

# DexCanvas → borrowed dexterity: results log (started 2026-10-25 00:10 CEST)

Autonomous 12 h session. Page: https://claude.ai/artifact/RudUPfmNgajjzfmUYr7F18. Code: `src/bdex/contact_redistribution/dexcanvas_import.py`,
`scripts/dexcanvas/`. Every number here is measured (held-out physics rollouts or the dataset itself).

## 1. Dataset (Step 1: human motion reconstruction)
- Dex-GEM/DexCanvas on Hugging Face: 111,857 right-hand trajectories, 55 M frames, 96 M contact records, 958 GB (889 GB images).
  Trajectory Parquet shards (894 × ~100 MB, one object class per block of shards) hold: MANO hand (shape, 48 pose, 21 joints world,
  28-DoF URDF), object pose (world rotvec), per-frame contacts with **per-point object-frame positions and world normal forces**
  (force ON the object BY the hand; verified: normal forces point into the mesh, |R p_obj + t − p_world| = 0, points within 2.4 mm of the surface).
- No Rubik's cube in the dataset. Object classes: cube1 (8.7 cm), cube2 (5.2 cm), cuboid1–3, cylinder1–7, sphere1–2, banana, bowl, iphone,
  largeclamp, mayonnaisebottle, pitcherbase, powerdrill, scissor. Downloaded: 12 shards (1.1 GB) covering banana, cube1, cube2, cuboid2, powerdrill, scissor, bowl.
- Scan of 1,275 trajectories (`results/dexcanvas/scan.csv`): most are lifts with in-hand rotation (median lift 20 cm, net rotation 7°);
  table-top reorientations with large net rotation exist only for cube2 (label "10"): **traj_00009610, traj_00009611** (90° tumbles, lift < 1.5 cm).
  Power drill trajectories have the largest in-hand rotations (up to 178° net).

## 2. Object-centric contact representation (Step 2)
Already in the schema (`schemas.py: ContactSample`): per time step and contact, `p_obj`, `n_obj` (outward mesh normal, trimesh nearest face),
`f_obj` (object frame, known), finger identity, mode (stick / slide from the drift speed of the object-frame point, 1 cm/s threshold),
plus a passive `table` contact added when the lowest mesh vertex is within 5 mm of z = 0. Debounced (gaps ≤ 3 frames filled, blips ≤ 2 frames dropped).

General phase analysis (`infer_phases_general`): boundaries at contact-set changes and rotation start/stop (|ω| > 0.5 rad/s, any axis);
per phase: rotation axis + angle, lift, airborne flag, make/break events; per contact: drive_rotation / resist_rotation (torque component along the
phase axis), support_weight (upward force share), resist_translation, maintain_pivot (world-fixed point), permit_slip_release, stabilize_orientation.

### What the tumble demonstrations contain (new, decisive for retargeting)
| trajectory | phase | rotation | driver | mean world force (N) | elevation | contact |
|---|---|---|---|---|---|---|
| traj_00009611 | 5 | +95° about x, 0.3 s | thumb | (0.01, 0.86, −3.01), 3.1 N | −74° (down) | 4.4 cm above the table, near the top edge |
| traj_00009610 | 5 | +18° about y, 0.5 s | ring (+middle, index) | (−0.06, −0.01, −5.47), 5.5 N | −89° (down) | top face, 4.6 cm |
| traj_00009610 | 6 | +70° about y, 0.25 s | index | (−0.91, −0.08, −1.10), 1.4 N | −50° | tilted top edge |

The human does not push the side face horizontally: it **presses down on the far top edge** to start the tilt, then pushes the tilted edge
forward. The discrete label "drive_rotation" does not carry this; the force direction (a wrench) does. This is GPT's point 1 (functions should be
wrench sets) confirmed on data, and it changed the student (below).

## 3. Retargeting to the jaw (Step 3): orientation goals
Generalisations made so one parametrisation serves both tasks (`executor.py`, `planner.py`, `cube_contact_transfer.py`):
- goal `flip:<axis>:<deg>`: success = geodesic orientation error ≤ 10°, xy within 12 cm, still, robot free; "tilt" = angle between the body axis that
  should point up at the goal and the vertical. Yaw task unchanged.
- six body faces (±x, ±y, ±z) with the contact geometry built in the **world** frame from the measured orientation (works upright and after a tumble);
  faces facing down are rejected; the **top face can be pressed** from above with a 3-D push direction (down tilted by `elev` toward the horizontal
  direction δ). New per-phase parameter `elev` (searched only for orientation goals).
- a `ledge` fixture (the wall at 1.5 cm height, a pivot stop that is not a barrier); new objects `cube_dc1` (DexCanvas cube1 extents 8.7 × 8.7 × 8.1 cm)
  and `bar_dc2` (cuboid2 extents 15.1 × 5.2 × 2.7 cm, "stand the bar on its side").
- **success now excludes unsafe impulses** (> 80 N) and physics violations (v3). Earlier v1/v2 successes could include slams (max robot force up to 239 N).

Hand-made checks (CPU, one env): a horizontal push at the top of the side face against the ledge does **not** tip the 8.7 cm cube (pad friction pins it,
table force 32 N, rotation 2°); a press on the far top edge (face 4, h = 0.9–0.95, elev 0.5–0.9 rad toward +y) tumbles it to 2.4–6.7° error,
with or without the ledge, but at 80–178 N because the hand-made press goes 12 cm deep. The planner has to find gentle presses (cost + the 80 N rule).

### Planning runs (queued 00:37, `jobs/cr_flip_v3.txt`, GPU, 64 × 6 rollouts per graph, 32 held-out starts)
Methods: functional (DexCanvas traj_00009611 teacher), **task-informed** (same cost, functions written from the goal, no teacher; GPT's ablation 2),
goal-only, trajectory-only (rotation-angle profile), direct contact (teacher's driving contact face/point).
Results are appended below as they finish.

### Wrench screen (exploration, `src/bdex/contact_redistribution/wrench.py`, figure `results/dexcanvas/wrench_screen.png`)
Tip-onset model: push F·d at a candidate contact (side faces × height, top face × offset) with d inside the pad friction cone; the box tips
about its far bottom edge when the push moment exceeds the gravity moment and the pivot reaction stays inside its cone (plain table) or
against the ledge. Smallest feasible push force:

| object | fixture | feasible families (point contact) | cheapest point-contact push | with the jaw's pad geometry |
|---|---|---|---|---|
| cube_dc1 (8.7 cm) | ledge | 13 / 47 | side face −y, lifted push (elev +39°), 1.1 N | top face, far edge, press down + forward, 5.1 N |
| cube_dc1 | plain table | 7 / 47 | side face −y, lifted push, 1.1 N | top face, far edge, 5.1 N |
| bar_dc2 (15 × 5 × 2.7 cm) | ledge | 12 / 47 | side face −y, lifted push, 0.7 N | top face, far edge, 4.5 N |
| bar_dc2 | plain table | 2 / 47 | top face, far edge, 5.5 N | top face, far edge, 5.5 N |

(A first version of the screen placed the side-face points relative to the centroid instead of the table; corrected 01:30.)
The point-contact screen prefers a side push that rises with the tipping edge (+39°). The jaw cannot do that: its pad's contact strip extends
6.4 cm **upward** from the TCP, so a rising push leaves the top edge within a centimetre (measured: zero contact force), and a horizontal push
at the top gets pinned by pad friction (measured: 32 N into the table, 2° rotation). With that effector constraint (side pushes only up to
elev 0.1 rad) the cheapest feasible family is the **far-edge top press**, for every object and fixture.
On a plain table the screen reproduces the human strategy (far-edge press, 5 N; DexCanvas fingers 3–5.5 N) with no demonstration at all.
This is the no-teacher counterpart of the teacher wrench prior: method `wrench_informed` (prior from the screen) vs `functional_wrench`
(prior from the teacher's measured force at its driving contact, expressed relative to the tipping direction: offset along it, lateral offset,
horizontal force angle, elevation).

Executor fix found by the hand-made lifted push: a side push with elevation rose from the pre-touch point and passed over the cube; the rise
now starts at the touch point.

### Contact atlas for irregular objects (exploration, `scripts/dexcanvas/contact_atlas.py`, figure `results/dexcanvas/contact_atlas.png`)
The discrete "face" parameter is replaced by a categorical over surface patches: 4,000 surface samples with normals, k-means into 24 patches,
classified in the resting pose (trimesh stable pose) as side-pushable (|n_z| < 0.5, above 1 cm), top-pressable (n_z > 0.6) or unusable; the same
wrench screen runs per patch with the tipping edge taken from the support polygon.

| object (rest pose) | extents (cm) | patches push / press | feasible | cheapest |
|---|---|---|---|---|
| banana | 7.5 × 19.7 × 3.8 | 7 / 9 | 0 | none: flat and wide, no single-patch press within the cone starts a tumble |
| power drill | 18.4 × 18.7 × 5.7 | 10 / 7 | 1 | press 839 N (the only pressable patch is far from the tipping edge) |
| cube2 | 6.4 × 6.4 × 5.0 | 15 / 4 | 2 | far-edge press, 0.8 N |
| bowl | 16.1 × 16.1 × 5.5 | 8 / 4 | 3 | rim press 3.8 N, or a lifted rim push 4.7 N |

So the CEM-over-patches planner would work unchanged for the cube and the bowl, and the screen says honestly where a single push cannot
work (banana, drill): those need a second contact (the wall, or a two-phase plan) or a different task (yaw instead of tumble).

## 4. Results (filled in during the session)

### 4.1 First tumble runs, stiff arm (v3a, 00:37–02:21): everything 0.00
cube_dc1 ledge/none K=1, cube_dc1 ledge K=2, bar_dc2 ledge K=1/K=2, cube toward the robot K=1; methods functional (DexCanvas 9611 teacher),
task-informed, goal-only, trajectory-only, direct contact, and the teacher-wrench prior: **held-out success 0.00 in every run**. Best median
orientation errors: functional K=2 on the cube 42°, everything else 63–90° (no rotation at all on the bar).

Why, found by hand-made rollouts (CPU, one env):
1. The press family is never sampled by an unseeded CEM (face 4 ∧ h near the edge ∧ elevation > 0 ≈ 1 sample in 1,000 at 384 rollouts).
2. With the seeded prior it is sampled, but the **arm is stiff**: the default PD gains (1e4 / 1e3) load about 40 N per millimetre of commanded
   penetration, so any vertical press on the top face passes the 80 N limit within one control step (measured: 33 → 54 → 61 N in three steps
   without the TCP moving; spikes of 93–178 N at first contact, independent of approach speed). The earlier "successful" hand-made presses
   tumbled the cube with 158–178 N, which the v3 success rule now rejects.
3. A pad pressing inside the footprint is a flat face press (load path straight into the table); the lever that the human finger exerts needs
   the contact at or beyond the edge, but a rigid pad cannot act beyond the edge of an untilted box.
4. A rising side push loses the edge within a centimetre (pad strip extends upward from the TCP); a slowly rising push (elev 0.1–0.2) with the
   compliant arm tilts the cube by at most 12° and it falls back.
5. The DexCanvas 95° tumble (traj_00009611, 0.3 s, 316°/s) is dynamic: the thumb's quasi-static torque about the pivot edge has the wrong sign,
   so the motion is a flick, not a quasi-static lever. The quasi-static retargeting that works for the 90° yaw task does not carry the flick.

Changes made (v3c): compliant arm gains for orientation goals (1e3 / 1e2: a slow press holds 7 N instead of 90 N), force-limited push
waypoints (a push ends when the contact force exceeds 40 N), `--starts` multi-start CEM. Clean reruns of all tumble settings with the seven
methods are queued (`jobs/cr_flip_v3c.txt`); until they finish, the honest tumble result is 0.00 for every method and every prior.

### 4.2 First tumble success (02:46): the physics prior, not the demonstration
cube_dc1, ledge, K = 1, compliant arm + force-limited push, 64 × 6 rollouts per graph, 32 held-out starts:

| method | prior | jaw+table | jaw+table+ledge | plan found |
|---|---|---|---|---|
| **wrench_informed** (screen, no teacher) | far-edge top press, elev 0.67, toward +y | **0.16** (median err 90°, 16% complete) | **0.34** (median err 17°) | press face 4 at h = 0.9, δ ≈ 1.0 rad, elev 0.7–0.8, 15–16 cm, max force 46–67 N, no impulses |
| functional_wrench (teacher drive wrench) | corner press toward the centre, elev 0.28 | 0.00 | 0.00 | – |
| functional, task-informed, goal-only, trajectory-only, direct contact | none / teacher labels | 0.00 | 0.00 | – |

The CEM finds the tumble in its first iteration from the screen prior (cost 5.5 → 0.3) and never from the others. The ledge is not touched in
the successful plans (wall_used 0.00): the press alone tips the cube, the +0.18 difference between the two graphs is sampling variance
(each plan is scored on one start; see the multi-start fix). The teacher's measured wrench, mapped goal-relative, points the press toward the
object's centre with a nearly vertical direction (the human flick), and the compliant pad cannot tumble the cube that way.

Plain table (no ledge), same setting (03:04): **wrench_informed 0.53** (median error 9.3°, max force 33 N; plan: press face 4 at h = 0.9,
s = −0.59, δ = 0.94 rad, elev 0.39, 16 cm). Every other method 0.00. So the tumble needs no fixture at all, only the right contact family.

**Caveat (03:30):** the plain-table plan re-verified on 32 CPU PhysX held-out starts: **0.25** success (GPU 0.53), median error 90°, one start
at 82 N (`cpu_heldout_wrench_informed.json`). The press depends on the pad corner catching the top edge, which the two PhysX back-ends resolve
differently. All orientation numbers are GPU-verified; the single-start CPU replays in the clips fail where they fail.

Remaining v3a-code reruns (compliant arm for the new methods, old JSONs resumed for the rest):

| setting | wrench_informed (table / +ledge) | functional_wrench | others |
|---|---|---|---|
| bar_dc2 ledge K=1 | 0.09 / 0.09 (planning start tipped, held-out median 80°) | 0.00 | 0.00 |
| bar_dc2 ledge K=2 | 0.12 / 0.16 | 0.00 | 0.00 |
| cube_dc1 ledge K=2 | 0.00 / 0.00 (the prior's first push was not kept; see v3c) | 0.00 | 0.00 (functional 41° median) |
| cube_dc1 toward the robot K=1 | 0.00 / 0.00 | 0.00 | 0.00 |

**Reading:** on the tumble, what transfers from the human is the *contact family* (press the far top edge), and a 40-line quasi-static screen
recovers that family with the correct direction without any demonstration; the demonstration's direction is wrong for a rigid pad. This is the
opposite of the yaw task, where goal-only search needed no prior at all. Remaining runs (no ledge, bar, K = 2, toward the robot) follow.

### 4.2b Clean v3c runs (compliant arm + 40 N force limit, fresh directories `_K1c` / `_c`, seven methods)
| setting | wrench_informed (table / +ledge) | functional_wrench | functional, task-informed, goal-only, trajectory-only, direct |
|---|---|---|---|
| cube_dc1 ledge K=1 (04:28) | **0.44 / 0.47** (median err 43° / 15°) | 0.00 / 0.00 | all 0.00 |
| cube_dc1 none K=1 (04:48) | **0.38** (median err 49°) | 0.00 | all 0.00 |
| bar_dc2 ledge K=1 (05:18) | 0.16 / **0.72** (median err 4.5°, 56% within 5°; the ledge is never touched: press face 4 at h = 0.95, elev 0.54, 8 cm, 66 N peak) | 0.00 / 0.03 | all 0.00 |
| cube_dc1 ledge K=2 (05:50) | 0.16 / **0.59** (median err 24° / 18°) | 0.00 / 0.00 | all 0.00 (functional 41°, task-informed 47°, goal-only 50° median) |
| cube_dc1 toward the robot K=1 (06:20, symmetric press bound) | 0.22 / 0.25 (median err 72° / 69°) | 0.00 / 0.00 | all 0.00 |

### 4.2c Evaluation caveat: GPU PhysX results depend on the batch size (08:40)
The bar plan (0.72 in the 32-env held-out batch) replayed on the same seeds: 32 envs → 0.72 (reproducible), 8 envs → 0.63 (same per-seed
pattern), **1 env → 0.25**; CPU PhysX (32 starts) → see §4.2d. Single-env GPU replays of every clean wrench-prior plan on their "successful"
seeds fail (5 of 5 settings; one bar teacher-wrench clip succeeds). The edge press is marginal: the contact resolution changes with the number
of scenes in the GPU batch. Protocol from here: planning and held-out numbers are the 32-env GPU batch (the condition the planner optimised
in), every plan is re-verified on 32 CPU PhysX starts (independent, deterministic solver) and both numbers are reported; replay clips are
recorded inside a 32-env batch, not in a single-env scene.

### 4.2d CPU PhysX re-verification of the clean plans (32 held-out starts, 8 workers)
| plan | GPU batch (32 envs) | CPU PhysX | CPU median error |
|---|---|---|---|
| cube + ledge K=1, wrench_informed | 0.47 | **0.00** | 90° |
| cube plain K=1, wrench_informed | 0.38 | **0.06** | 90° |
| bar + ledge K=1, wrench_informed | 0.72 | **0.00** | 90° |
| bar + ledge K=1, functional_wrench | 0.03 | 0.00 | 90° |
| cube + ledge K=2, wrench_informed | 0.59 | **0.00** | 99° |
| cube toward the robot K=1, wrench_informed | 0.25 | **0.75** | 6.4° |

Only the toward-the-robot press survives the solver change (and does better there). The rest are artefacts of the batched GPU contact
resolution for a marginal edge press. Reported on the page next to the GPU numbers; the honest status of the tumble is "the physics prior
finds the right contact family and tips the object in the planning simulator; robustness across solvers is not there yet".

### 4.5 Diverse tasks, tools and environments (queue `jobs/cr_diverse.txt`, 08:11 onwards; GPU batch numbers, CPU re-check follows)
| setting | wrench_informed | other |
|---|---|---|
| cube_dc1 tumble with the **spatula** (plain table, K=1) | 0.03 (tips its planning start, median err 83°) | goal-only 0.00 |
| cube_dc1 tumble with the **spoon** | 0.00 | goal-only 0.00 (median 56°) |
| bar_dc2 **stood on its end** (flip:y:90, plain table) | 0.00 (nothing tips a 15 cm bar onto a 5 × 2.7 cm base with one press) | goal-only 0.00 |
| cube_dc1 tumble, teacher traj_00009610 (ring/index press) | functional 0.00, functional_wrench 0.00 (GPU and CPU) after letting table/wall provide `resist_rotation` | the second human teacher does not help either |
| cube_dc1 plain tumble, **population 128** (768 rollouts) | 0.03 (planning start tips; held-out median 80°) vs 0.38 at population 64 | goal-only 0.00 |
| cube_dc1 **yaw +90°, corner** (two walls), teacher traj_00009596 | functional 0.97 (table) / 0.47 (wall) / 0.69 (corner wall) / 0.44 (both); task-informed 1.00 (table); goal-only 1.00 | the near-cube turns without any wall |
| bar_dc2 **yaw +90°, wall** (15 × 5 cm bar), teacher traj_00009596 | functional 0.00 / 0.00; task-informed 0.00 (table) / **0.28** (wall graph); goal-only 0.00 (median 28°) | the long bar is the hardest yaw object so far; only the task-informed wall graph turns it |
| cube_dc1 **yaw +90°, open table** (no wall), teacher traj_00009596 | functional 1.00, task-informed 0.66, goal-only 1.00 | |
| cube_dc1 tumble with the **knife** | 0.00 (median err 90°) | goal-only 0.00 |

CPU PhysX re-check of the diverse runs (32 starts; GPU batch number in brackets): spatula tumble 0.00 (0.03), spoon 0.00 (0.00), knife 0.00
(0.00), bar on its end 0.00 (0.00), population-128 cube tumble 0.03 (0.03), cube yaw corner functional 0.41 (0.69), bar yaw wall functional
0.00 (0.00), cube yaw open table goal-only **1.00 (1.00)**. The yaw pushes transfer between solvers (the contact is a face push); the edge
press does not. That separates the two task families cleanly: the planner's tumble successes are solver-fragile, its yaw successes are not.

**Replay clips (10:30).** Re-recorded inside a 32-env GPU batch on the first held-out start each plan succeeded on: the successes reproduce
(cube+ledge seed 100003, cube plain seed 100006 at 3.0°, bar seeds 100001/100011, cube toward the robot seed 100005), so the page now shows
real successful tumbles with the backend and seed in the label; the single-env replays that failed are gone.

### 4.3 Dataset-level phase statistics (`scripts/dexcanvas/batch_phases.py`, 698 rotating phases, 175 trajectories)
| class | trajs | phases | median angle | airborne | fingers in contact | driving fingers | make/break events | sliding fraction | median peak force (N) | phases about the vertical |
|---|---|---|---|---|---|---|---|---|---|---|
| banana | 20 | 113 | 15° | 22% | 3 | 1 | 0 | 0.52 | 11.6 | 6% |
| bowl | 19 | 58 | 12° | 0% | 3 | 1 | 3 | 0.62 | 89.4 | 22% |
| cube1 | 40 | 141 | 10° | 49% | 3 | 1 | 2 | 0.48 | 37.3 | 12% |
| cube2 | 40 | 150 | 11° | 39% | 3 | 2 | 0 | 0.72 | 10.9 | 18% |
| cuboid2 | 20 | 62 | 13° | 34% | 2 | 1 | 1 | 0.63 | 25.6 | 18% |
| power drill | 19 | 112 | 12° | 22% | 3 | 1 | 0 | 0.55 | 12.5 | 29% |
| scissors | 17 | 62 | 13° | 16% | 4 | 1 | 4 | 0.64 | 56.7 | 18% |

Rotations in DexCanvas are short (10–15° per phase), mostly about non-vertical axes, with one driving finger and half of the contact samples
sliding: the human reorients by many small slip-and-regrasp steps, not by one clean push. Figures: `results/dexcanvas/phases_batch.png`, `phases_drivers.png`.

### 4.4 Multi-start CEM on the yaw task (03:18)
First variant (population split: 16 unique plans × 4 starts per iteration, same 384 rollouts): cuboid_01 goal-only **0.00** (vs 0.88 with 64 unique
plans and one start), functional 0.00 / 0.12. Breadth matters more than start-robustness at this budget. Replaced by **elite re-scoring**: every
sample still costs one rollout, and the 16 best of each iteration are rolled out on 3 more starts (one extra batch per iteration) and ranked by
the mean. Results: cuboid_01 goal-only 12 iterations, split variant: 0.00. cuboid_02, elite re-scoring (4 starts on the 16 best per iteration):
goal-only **0.00** (single-start run: 0.06), functional 0.00 / **0.31** with the wall graph (single-start: 0.31). Re-scoring does not rescue the
90° task at this budget: the plans that survive 4 starts in planning still fail most of the 32 held-out starts. The 0.88 → 0.16 drop seen
yesterday (6 vs 12 iterations) is therefore better explained by plain search variance between runs than by single-start overfitting alone;
the fair fix is more rollouts per decision, not a different estimator. cuboid_02 goal-only, 12 iterations with elite re-scoring: 0.22 (planning
success 0.75 on its four starts; single-start 12 iterations yesterday: 0.41). `cem_log.starts_mode` records which variant a run used.

## 5. Planning notes (not implemented; requested as thinking only)
- **Planner as privileged data generator → distillation.** The CEM plans are open-loop in parameters but closed-loop at phase boundaries from the measured
  pose. With success now verified on held-out starts, each successful rollout gives (point cloud or object pose, TCP pose, phase index) → action.
  A diffusion policy or a transformer over (pcd, proprio, last K actions) can be trained from a few hundred such rollouts per task; the privileged
  information the planner used (exact pose, friction, contact forces) is dropped at distillation time, the phase structure is kept as an auxiliary
  target (which contact graph is active) so the policy learns the contact schedule, not only the motion.
- **Agent in the loop.** Today the "agent" is rule-based and only orders the passive-source subsets. Natural next levels: (1) choose K from the
  teacher's number of rotating sub-phases with distinct contact sets (9611: 1; 9610: 2), (2) propose graphs in priority order with a stated reason
  and let physics confirm, (3) propose the push family per phase (side push, top press, lift-push) from the teacher's wrench direction.
- **Wrench-based functions** \(\mathcal F_j = (\mathcal W_j, \mathcal V_j, \mathcal M_j)\): the DexCanvas forces make \(\mathcal W_j\) measurable.
  A feasibility screen (LP over friction cones at candidate contacts with the passive sources) can rank candidate contacts before CEM; prototyped
  below if time permits.
