# Phase 6.1 execution plan: layered, label-complete data collection with periodic model checks

Written: 2026-11-28 02:12 CET (from the user's Phase 6.1 brief of the same night). Status file: HANDOFF_61.md. Decisions with timestamps:
DECISIONS_61.md. Chronology: RUN_LOG_61.md. Nothing is committed (user rule); code identity = file hashes in the manifests.

## 0. Purpose and scope

Phase 6 produces the final simulation experiments of the RSS 2027 paper (tools as temporary end-effectors, learned dynamics + MPC). Phase 6.1
is the **data phase**: collect one large, diverse, fully labelled dataset that later phases (6.2, 6.3) can reuse for every hypothesis test
without new collection, and track progress by periodically training the default model and running a closed-loop MPC test.

Out of scope for 6.1 (user instruction): testing individual hypotheses. Hypothesis tests start once the dataset is large (6.2 / 6.3). The
hierarchical (per-tick gate + outcome) world model is dropped (Phase 5.8: falsified at that scale).

The three paper hypotheses that the data must support (tested in 6.2 / 6.3, frozen here so the data covers them):

| Factor (6.2 / 6.3 ablation) | Levels | What the data must provide |
|---|---|---|
| Model family | ensemble MLP / DiT | identical inputs and targets for both |
| Geometry conditioning | none / PointNet object + tool (+ fixture) | object, tool-with-grasp and fixture point clouds per transition |
| Prediction granularity | per-tick world model / primitive outcome model | every tick of every simulated candidate, plus its terminal outcome |
| Data size | milestones 100, 200, 500, 1000, 1500, 2000 per cell | layered, balanced collection; a frozen snapshot index at every milestone |

## 1. What was learned in Phases 2-5 that this plan uses

| Finding (phase) | Consequence here |
|---|---|
| Privileged teacher with simulator ranking of all candidates, executor of Phase 5.6 (reachability check, refinement candidates, hinge cost, 2x pool, measured stop) is the strongest data source (5.5, 5.6) | teacher / on-policy collection = this teacher with --rank-all; every simulated candidate is a recorded transition |
| Face-change prediction is the lever for repose; data size matters more than reweighting at fixed size (5.5b) | targeted rare-transition sources and a 25 % rare-transition share; layered growth to large size |
| Exact per-tick logs from the original simulation, not replays: replay reproduced the landing face in only about 75 % of face changes because candidate parameters were rounded (5.5b, 5.8 I1) | log per tick during the teacher's own simulation; store candidate parameters at full precision; replay test on a sample |
| Per-tick model must start from the planning-time state, not the first contact tick (5.8 I10: TCP gap p90 5.8 cm, face recall 0.18 -> 0.06) | per-tick episodes start at the decision tick and include the approach |
| End-of-primitive event has one positive tick per episode (5.8 I9) | log termination cause and tick explicitly |
| Contact-mode labeller's "unknown" class dominates confusion (5.8 Fig. modes) | keep raw contact tokens (point, normal, impulse) per tick so labels can be recomputed later |
| Outcome DiT transfers better than the MLP to unseen tool-object pairs (5.8 Gate B / C) | default model = outcome DiT (user choice: with PointNet geometry, see D3) |
| GPU breaks after suspend; oomd at about 15 GB anonymous memory; parallel evaluations got killed (5.7, 5.8) | memory-gated worker pool, serial heavy evaluations, GPU temperature gate, never suspend |
| Overnight stalls after an OOM went unnoticed for hours (user report) | systemd-supervised orchestrator with automatic restart + 30-min agent watchdog |

## 2. Systems

### 2.1 Tools (held, rigidly attached after grasping)

Training (15): apple 013, banana 011, scissors 037, fork 030, Phillips screwdriver 043, tennis ball 056, softball 054, tomato soup can 005,
pear 016, mug 025, cracker box 003, Lego Duplo 073-b, sponge 026, mustard bottle 006, bare gripper (no tool).
Test (8, never in training; 1-2 per category): flat screwdriver 044, adjustable wrench 042 (hand tools); tuna fish can 007, bleach cleanser 021
(boxes / cans / bottles); peach 015 (fruit); baseball 055 (balls); cups 065-c (kitchenware); toy airplane 072-c (toys).

### 2.2 Grasps: 5 stable grasps per tool, then frozen

Method (off the shelf, D2): sampling-based grasp synthesis with physics-based stability evaluation, following ACRONYM (C. Eppner, A. Mousavian,
D. Fox, "ACRONYM: A Large-Scale Grasp Dataset Based on Simulation", ICRA 2021): sample parallel-jaw grasps on the mesh, then keep the grasps that
survive a simulated acquire + hold + shaking/transport test under gravity. Implementation: the repository's Phase 3.2 funnel
(src/opportunistic_play/grasps32/proposals.py: 1 600 geometric proposals in five affordance families -> geometric screens -> 128 stratified ->
physical screen of scripts/v31/grasps31_screen.py: acquire, hold 1 s, five transport stages). A grasp is **stable** when acquire, hold and
transport all pass (the ACRONYM criterion; the Phase 3.2 external-load test is not required because the tool is rigidly attached afterwards).
Five grasps per tool are chosen for diversity: one per affordance family first, then farthest-point in grasp pose. Execution then attaches the
tool rigidly at that grasp (no in-hand slip, user instruction). The bare gripper has one "grasp" (closed jaw).

### 2.3 Target objects (manipulated by contact only)

Training (10; 2 boxes + 8 diverse geometries, all SPLIT_V3 training objects): wood block, foam brick (boxes); Lego Duplo 073-a, coast guard
boat, Thomas train, plant container, rhino figure, triceratops, fish toothbrush holder (irregular); Nintendo 3DS XL box (elongated).
Test (8; SPLIT_V3 test objects, diverse): Crayola crayon box, school bus, Epson ink cartridge (box-like); letter holder, VTech turtle, bunny rattle (replaces Ninja
Turtles figure, D16) (irregular); Granimals blocks wagon (elongated); dollhouse sink (cylinder).
Collision: convex decomposition (user standard); rendering: textured scan.

### 2.4 Fixtures (0 or 1 per scene, user standard; low fixtures only from 11-28 11:13, D26)

Only low fixtures, at most 1.5 cm tall (user, 11-28): rail 10 x 10 mm, rail 15 x 15 mm, step 60 mm wide x 8 mm, ledge 40 mm wide x 12 mm (all
30 cm long), each about 24 %, plus **no fixture** in 5 % of roots. Pose per root: yaw uniform (long side facing the object +- 30 deg), centre at
a gap of 2-10 cm from the object's footprint circle (fixture source: 1-3 cm), whole box on the table. Data collected before 11-28 11:13 also
contain rail 20 x 20 mm and wall 10 mm x 40 mm roots (about half of those roots); they are kept and labelled by fixture kind.

### 2.5 Physics (randomised per root, recorded per transition)

Ranges of Phase 3.9 (src/opportunistic_play/phase39/dr39.py): object density 150-1000 kg/m3 (log-uniform; mass = density x decomposition
volume), friction object 0.35-0.90, table 0.40-0.80, tool 0.40-0.90, fixture 0.35-0.90. Held-out physics region (never in training): object
friction > 0.80 and density > 700 kg/m3 together; training draws falling there are redrawn.

## 3. Cells, splits and milestones

- **Cell** = (training tool, grasp, training object): 15 tools x 5 grasps (bare gripper: 1) x 10 objects, minus held-out pairs. Fixture
  geometry / pose and physics vary per root inside a cell.
- **Unseen combination**: 15 of the 150 tool-object pairs are held out of training (fixed hash rule; every tool and object keeps at least
  eight training partners).
- **Splits recorded per transition**: in-domain (training cells; evaluation uses roots never used in training); unseen combination; OOD
  geometry (test tools and test objects); held-out physics.
- **Milestones** per cell: 100, 200, 500, 1 000, 1 500, 2 000 transitions. Collection is **layered**: every cell reaches 100 before any cell
  goes beyond 100, then 200, and so on. Within a layer, cells are served round-robin in order of fewest transitions. At each completed layer
  a frozen snapshot index (list of transition files) is written, so the dataset at any milestone can be rebuilt exactly.
- **Adaptive stop** (user): a cell stops early in a layer when its last 200 transitions add < 2 % new occupied bins of (start face, yaw
  bin, fixture-relative position bin, primitive family, tool-contact mode sequence class); logged, never silent.

## 4. Collection sources and composition

Object size class (geometry only, D26): **large** = longest hull extent >= 14 cm and middle extent >= 8 cm (training: wood block, fish
toothbrush holder, 3DS box; tests: Epson cartridge, letter holder, VTech turtle); all other objects are **small**.

| Source | What it is | Candidate pool per decision (x2) | Large objects | Small objects |
|---|---|---|---|---|
| Teacher / on-policy | privileged teacher, random task, ordinary random start | table pivots 9, edge flips 5, fixture routes 3 | 20 % | 30 % |
| Fixture flips | fixture placed 1-3 cm from the object; 60 % of reorientation / repose roots have face-change goals | fixture routes 6, table pivots 6, edge flips 2 | 35 % | 50 % |
| Edge flips (large objects only) | object starts 1-4 cm from the table edge: push to the edge, expose a corner, lift / flip there | edge flips 8, table pivots 6, routes 2 | 35 % | 0 % |
| Coverage | least-visited (rest pose, yaw) start of the cell | as teacher | 10 % | 20 % |

Loss avoidance (user: objects must not be pushed off the table): small objects start >= 6 cm (plus footprint radius) from the table edge,
are never used in the edge source and get at most one edge-flip candidate per decision. Object losses remain labelled data (the teacher
avoids them through its loss penalty) and their share is reported per size class.

Target transition composition (by measured outcome class; user): 50 % push / slide / contact approach, 25 % yaw / reposition / post-flip
refinement, 25 % face change / table, fixture or edge pivot / second tip / recovery. The orchestrator measures the composition per cell and
shifts the source mix toward the target (bounded at 20-60 % per source); the realised composition is reported, not assumed.

Teacher settings (Phase 5.6/5.7 privileged teacher): --arm sim --pool full --pool-mult 1 --kin-check --refine-multi --sel-cost hinge
--stop-rot 12 --stop-pos 2.4 --rank-all --record --branch-out, at most 4 decisions per collection root (diversity across roots rather than
long trials). Episodes end immediately after the measured goal hold (no idle ticks).

## 5. Labels stored for every transition (one simulated candidate primitive, typically 20-50 ticks)

Per tick (from the decision tick to settle, at 10 Hz): robot joint positions; object pose and twist; TCP pose and twist; held-tool pose and
twist; contact tokens of the three pairs (tool, table, fixture: flag, point, normal, impulse) and their 8-way contact mode; nominal (planned)
command and realised executed command; executor phase. Per transition: initial state; tool id, grasp transform T_GT, object id, fixture
geometry and pose; candidate primitive parameters at full precision; termination tick and cause; terminal pose, landing face, loss flag;
physics parameters; split labels; source and composition class; root seed and decision snapshot reference (replay).

Replay check: a 1 % sample of transitions is re-simulated from its snapshot every layer; agreement (same landing face, < 3 deg, < 1.5 cm) is
reported.

## 6. Goal validity (before any evaluation and for collection goals)

A goal is valid only if: the object's hull at the goal pose, resting on the table, does not intersect the fixture (2 cm clearance), the
table edge or the workspace bounds; the goal orientation is a stable rest pose (COM projection inside the support polygon with margin); the
goal position is inside the reachable workspace. Invalid goals are redrawn (up to 20 times); if none is valid the trial is recorded as
INVALID_GOAL and excluded from success rates (counted and reported). Goals that require fixture contact to reach remain valid.

## 7. Periodic model check (every 3-4 h and at every milestone)

Default model (user): outcome DiT with PointNet geometry conditioning of tool (with grasp) and object (and fixture), trained on all data
collected so far (GPU). Then a closed-loop MPC test with the Ours 5.6 controller on a fixed test route, run once per check:

| Suite | Trials | Content |
|---|---|---|
| In-domain | 36 | 12 training cells x 3 tasks, fresh roots |
| Unseen combination | 18 | held-out pairs |
| OOD geometry | 18 | test tools and test objects |
| Held-out physics | 12 | in-domain cells with physics from the held-out region |

Reported: success per suite and task, losses, invalid goals, latency; curve of success vs data size. Models of every milestone are kept
(data-size ablation). Hypothesis-specific ablations wait for 6.2.

## 8. Throughput, safety and resumption

- **Parallelism**: CPU physics (PhysX CPU) is single-threaded per environment; the lever is the number of concurrent worker processes, bounded
  by memory (about 0.6-0.8 GB each) and 20 logical CPUs. Target 14-16 collection workers; the pool shrinks automatically when bdex.slice
  anonymous memory exceeds 12.5 GB and grows below 10.5 GB. Training uses the GPU (temperature gate 80 deg C); test units run when a check
  is due, taking CPU slots from collection temporarily. GPU-parallel simulation (ManiSkill GPU PhysX) is not used: the executor relies on CPU
  contact queries and state save/restore; porting is recorded as a later option (D7).
- **Resumption**: every root writes its record and branch store atomically; the orchestrator rebuilds all counts from disk at start and is
  run by systemd with automatic restart; a killed worker loses at most its current root. Kill test before relying on it.
- **No idle time**: orchestrator restarts itself; an agent watchdog runs every 30 min (fix, relaunch, update HANDOFF_61.md).
- **Disk**: about 10 KB per transition per tick-step stored compressed; budget checked hourly (stop below 30 GB free).

## 9. Videos (at the layer-300 milestone; user update 11-28, D24)

1. Data overview (about 30 min, accelerated): hundreds of tool-object-grasp-fixture combinations from the collected data.
2. MPC routes (accelerated): many test-route trials in different scenes.
3. World-model prediction error (about 10 min): predicted vs simulated outcomes.
Sidebar to the right of the scene: goal and current pose of the object drawn as a cube-like frame whose six faces / directions have six
distinct colours (as in Phases 2-3), not the textured scan. Accelerated playback is labelled with its speed factor (user instruction
overrides the 1.0x default for these overview videos).

## 10. Deliverables of 6.1

Dataset with milestone snapshot indices and a data card (composition, coverage, physics, splits); grasp catalogue 61 with stability results;
assets 61 (objects, tools, fixtures); periodic model checkpoints and test tables; videos; REPORT_61.md, HANDOFF_61.md updated at least hourly.
