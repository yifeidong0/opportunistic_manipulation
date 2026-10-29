# oct29 summary: when can extrinsic dexterity replace intrinsic dexterity?

*Status 2026-10-29 11:00. Simulation only (SAPIEN 3 / PhysX CPU). Branch `contact-redistribution`.*

**Where to find more:**
- Full report: `docs/oct29/REPORT.md`; single-file version: `docs/oct29/oct29_method_and_results.md`.
- Web page: https://claude.ai/artifact/Bca26qDhqGjPRjkiCoJbud.

**Unless stated otherwise:**
- a success number is held-out success over 12 noisy starts of one planned run (seed 0);
- "k/36" is pooled over seeds 0–2;
- success means the goal is reached at rest, with no explosion or fall and no sustained force above 80 N.

**Still running (the extended YCB tool library, section 6.6):**
- The rest of the extended-library screens and full runs, on CPU.
- The last 5 Qwen3 prompts and all rollout videos are blocked: after the PC's suspend, CUDA and Vulkan fail until `sudo rmmod nvidia_uvm && sudo modprobe nvidia_uvm` or a reboot.

---

## 1. Question and hypotheses

**Question:** when can the intrinsic dexterity of a multi-finger hand be replaced by extrinsic dexterity (environment contacts, tools, sequences) for a simple parallel gripper?

**Falsifiable claim:** a gripper plus at most one rigid tool and two passive fixtures solves a task the hand solves *iff*:
- every contact role the hand uses (support, pivot, drive, guide, hold in the air) can be held by the gripper, the tool or a fixture with a feasible contact wrench;
- the resulting contact modes are connected through passively stable resting states;
- no phase needs two independently controlled contacts at once.

**Hypotheses:**
- **H1.** Roles can be reassigned without losing feasibility, at a robustness cost.
- **H2.** Sequential operations through stable intermediates replace simultaneous control.
- **H3.** Reachable transitions between contact modes, not the modes alone, determine capability.
- **H4.** Passive constraints lower the precision needed.
- **H5.** A resource-dependent boundary exists, with task classes that stay inaccessible.

## 2. Method (complete; details in REPORT.md "Method: what oct29 adds" and Appendix A)

### Setup

**Robot and simulation.** xArm7 with the xArm gripper. Bounded end-effector-delta actions (≤ 2 cm, ≤ 0.08 rad per 0.05 s), 500 Hz physics, 20 Hz control.

**Teachers.** A MANO hand, physically simulated, running a scripted contact program optimised with CEM. All 7 benchmark tasks are solved by the teacher:
- box tip 90°, box flip 180°, box turn (in the air);
- ball up two 5 cm steps;
- tile pulled out of a slot, flipped and inserted into another slot;
- bar stood upright in a 4.4 cm tube;
- 8 mm plate flipped on a platform.

### Student pipeline (unchanged from oct28, except planner v3)

1. **Transition search** over resting states (tip / pivot chains, slides, climbs, carries; depth 2–4).
2. **Wrench LP** contact screen (push ≤ 25 N, grasp ≤ 60 N, μ_env 0.5; a contact is feasible on ≥ 80 % of keyframes).
3. **Transition validation:** each action alone in physics.
4. **CEM** (16 × 5) over the whole program, robust selection 5 × 3, then 12 held-out starts (±1 cm, ±5°).
5. **Planner v3** (new): if a fixture edge is more than 1.5 mm ahead, the object first slides into contact, then pivots. v2 rejected any stop not exactly 1 mm away. All 21 re-planned hand-made cells reproduce their v2 result exactly.

### Students (designs)

A design is one effector plus 0–2 fixtures.

**Effectors E1–E5:** gripper (grasp or push), push-only gripper, spatula, hook, rod.

**Extended library Y1–Y9** (YCB scans mounted on the wrist): spatula, fork, spoon, knife, flat screwdriver, hammer, adjustable wrench, skillet, plate.
- **Collision:** convex hulls of 1.3 cm slices along each scan's principal axis.
- **Mount, derived from geometry:** handle = the thinner end, gripped 3 cm in; functional end along +x; the thinnest direction of the functional end faces up.

**Fixtures:** stop (8 mm thick), wall (3 cm thick) or rail pair (2 cm thick), axis-aligned on the support surface, with bounded parameters:
- side and position (`anchor`);
- `offset` (gap to the object);
- `height`;
- `length`.

### Design proposers

Equal budget: 3 designs per task; the best-screened one is planned in full.
- **roles:** a rule from the teacher's physics description:
  - a pivot at an edge → a stop there;
  - an in-air turn → stops for sequential tip-overs;
  - a marginal release → a wall;
  - guided travel → rails;
  - effector chosen by required contact geometry.
- **random:** uniform over effectors and fixture parameters.
- **llm_geom / llm_named:** local free LLMs, 4-bit, on the 8 GB laptop GPU. They get the task and scene in numbers, the teacher's physics description, the effector library (geometry only, or geometry plus names) and the fixture ranges, and return 6 designs as JSON.
  - Qwen3-4B-Thinking-2507: thinking cut at 2000 tokens, 1000 on the extended library.
  - Qwen2.5-7B-Instruct.
  - Qwen3-8B did not fit next to the simulator.
  - Invalid numbers are clipped; malformed JSON is recovered item by item.
- **hand:** the oct28 hand-made students (reference, not budget-matched).

**Screen:** search + LP + validation, no CEM. Score = 2·[a sequence validated action by action] + the best fraction of validated actions − 0.05·(number of actions).

### Experiments

- **Boundary families** (goal only, mass fixed):
  - box tip with the box scaled ×0.6–1.25 and object friction 0.1 / 0.5;
  - ball steps 2 / 3.5 / 5 / 6.5 cm;
  - plate thickness 8–50 mm.
- **H1:** the teacher program re-simulated on the students' 12 starts under friction ×0.6 / ×1.4, mass ×0.7 / ×1.3 and start noise ×2, against the same perturbations on student plans.
- **H2:** search depth limited to 1 or 2 actions.
- **H3:** where each run stops in the funnel (search → LP → validation), against its success.
- **H4:** finished plans re-executed with degraded perception or actuation (the object stays nominal):
  - pose noise 1–10 mm;
  - a 1 cm pose bias;
  - no object feedback;
  - action noise 10 % / 30 %;
  - start noise ×3.
- **Seeds:** seeds 1–2 for the 17 cells the conclusions rest on, and for the whole box boundary family.
- **Placement grid:** stop gap 1–40 mm × height for box tip and box turn; a wall gap for the plate.

## 3. Executive verdict

**Promising as a boundary study, not as a transfer method.**
- On box-like reorientation, the gripper alone fails (0/36 over 3 seeds). Moving one of the hand's contact roles to a stop or a tool gives 35–36/36.
- The size × friction sweep shows a sharp grasp boundary at the jaw opening. The spatula is the most general resource; a fixed stop transfers poorly across object sizes.
- The ball and plate fail at every resource level: the ball through the arm's approach (accessibility), the plate through a barely stable intermediate rest. The tile needs a tool change.

**Novelty threat:**
- Shared grasping (Hou, Jia & Mason 2020) and HiDex (Cheng et al. 2024) already cover role substitution and joint contact planning.
- VLMgineer (2026) covers LLM tool design checked in simulation.
- What is new is the measured boundary.

**Risks:**
- mostly single runs (seeds moved several cells);
- the executor turns pose noise into failures;
- ball and plate measure the executor as much as the physics.

## 4. Results by hypothesis

### H5: what each resource level reaches

Best held-out success, seed 0.

| task | MANO hand | R0 gripper | R1 gripper + fixtures | R2 one tool | R3 tool + fixtures | R4 tool changes |
|---|---|---|---|---|---|---|
| box tip 90° | 12/12 | 0/12 | 12/12 | 12/12 | 8/12 | – |
| box flip 180° | 12/12 | 0/12 | 12/12 | 12/12 | 10/12 | – |
| box turn (air) | 12/12 | 0/12 | 12/12 | – | 12/12 | – |
| ball up stairs | 3/12 | 0/12 | 0/12 | 0/12 | 0/12 | – |
| tile slot to slot | 12/12 | 0/12 | 0/12 | 0/12 | 0/12 | 10/12 |
| bar upright in tube | 12/12 | 12/12 | 11/12 | – | – | – |
| plate flip | 9/12 | 0/12 | 0/12 | – | 0/12 | 0/12 |

**Seed check** (seeds 0, 1, 2):
- **Repeatable:** gripper alone 0/36 on all three box tasks; push + stop 36/36 (tip) and 36/36 (turn); two staged stops 35/36 (flip); spatula 35/36 (tip); grasp of the ×0.8 box 36/36.
- **Variable:** spatula + stop 8 / 4 / 10 and 6 / 4 / 10; spatula flip 12 / 7 / 7.
- **Withdrawn after seeds:** "the stop beats the spatula at low friction" (spatula 0 / 12 / 12).

### Box boundary, size × friction

Pooled over 3 seeds, n = 36. Each cell gives friction 0.30 / 0.50 (pair).

| box | gripper (grasp) | push only | push + 12 mm stop | spatula |
|---|---|---|---|---|
| ×0.60 (7.8 cm) | 36 / 36 | 25 / 0 | 0 / 14 | 25 / 32 |
| ×0.80 (10.4 cm) | 32 / 36 | 13 / 0 | 1 / 1 | 27 / 26 |
| ×1.00 (13 cm, benchmark) | 0 / 0 | 0 / 0 | 20 / 36 | 24 / 35 |
| ×1.25 (16.2 cm) | 0 / 0 | 0 / 5 | 12 / 12 | 29 / 29 |

**Reading the table:**
- Grasping works exactly when a box side fits the 8.9 cm jaw.
- The spatula covers every cell at ≥ 24/36.
- The 12 mm stop works only near the box size it was made for.

**Ball, step height 2 / 3.5 / 5 / 6.5 cm:** push 0, rails 0, rod + rails 1/12 at 2 cm, then 0. A 2 cm step needs only ~3 N of push. In every ball run, the arm's free-space approach displaces the 28 cm ball (2–70 cm) before the planned contact; its back starts 12 cm from the robot base. A non-rolling contact frame (`--sphere-frame`) gives an LP-feasible climb but still 0/12. Verdict: an accessibility failure of this scene and executor.

**Plate, 8–50 mm:** best is 1/12 (push + stop, 16 mm). The plans tip the plate twice by 90°, resting it on a 0.8–5 cm edge in between. *Inference:* this intermediate is barely stable, so H2's precondition fails. The teacher instead pivots it 180° in one palm-supported motion.

### H1: substitution costs robustness

| task | hand robustness (5 perturbations) | students (mean [min, max]) |
|---|---|---|
| box tip | 1.00 | 0.79 [0.72, 0.82] |
| box flip | 1.00 | 0.73 [0.62, 0.85] |
| box turn | 1.00 | 0.82 |
| bar (student keeps the grasp) | 1.00 | 0.95 |

- The loss is concentrated at friction ×0.6 (box tip: hand 12/12, students 0–4/8).
- The bar, the one task where the student keeps the hand's role, keeps almost all the robustness.

### H2: sequential instead of simultaneous

Search limited to 1 / 2 / 3 actions.
- **Box turn:** the hand turns it in the air; push + stop solves it with **one** tip (12 / 12 / 12).
- **Tile:** the in-air flip needs a two-tool sequence (spatula, then hook; 10/12).
- **Box flip:** no student has a 1-action plan; 2 actions reach 6–12/12. The teacher also flips in two tips, so the flip does not test H2.

### H3: validated transitions predict success

Where each oct29 run stops (seed-0 runs):

| where the run stops | runs | mean success | runs ≥ 6/12 |
|---|---|---|---|
| no resting-state path, or no LP-feasible contact | 23 | 0.00 | 0 |
| LP-feasible, no sequence validated action by action | 74 | 0.10 | 8 |
| a fully validated sequence | 68 | 0.65 | 49 |

Design screens tell the same story: every fully planned design without a validated sequence reached 0/12 (18 of 18); those with one averaged 0.61.

### H4: fixtures absorb systematic error, not noise

10 plans with ≥ 8/12, 5 using a fixture.

| condition | with fixture | no fixture |
|---|---|---|
| nominal | 0.90 | 0.97 |
| pose bias 1 cm | **0.92** | 0.68 (bar insertion 12/12 → 0/12) |
| pose noise 1 mm / 2 mm / 5 mm | 0.58 / 0.12 / 0.05 | 0.57 / 0.38 / 0.15 |
| no object feedback | 0.73 | 0.70 |
| action noise 10 % / 30 % | 0.37 / 0.05 | 0.47 / 0.15 |
| start noise ×3 | 0.47 | 0.82 |

Plans run almost as well blind as with exact feedback, while 5 mm pose noise destroys them. The executor's feedback paths amplify sensor noise.

## 5. Placement robustness (fixture placement grid)

- **Box tip, push + stop:**
  - heights 6 and 12 mm work at gaps 1–20 mm (10–12/12; one 0/12 outlier);
  - 40 mm: 8/12 and 2/12;
  - 24 mm high: no plan at any gap.
- **Box turn, spatula + 2 stops:**
  - 8 mm works at gaps 1–20 mm (11–12/12), 40 mm 6/12;
  - 16 mm: no plan up to 20 mm.
- **Go:** about a 2 cm working band, bounded at roughly 15 % of the object height.
- **Plate with a lean-against wall: inconclusive.** The planner tipped away from the wall in every run.

## 6. Who designs the student

### 6.1 Equal-budget comparison, base library E1–E5

Tasks with ≥ 6/12, best per task in order: box tip · box flip · box turn · ball · tile · bar · plate.

| proposer | tasks ≥ 6/12 | best per task |
|---|---|---|
| hand-made (reference) | 4 | 12 · 12 · 12 · 0 · 0 · 12 · 0 |
| rule from teacher roles | 3 | 12 · 0 · 12 · – · 0 · 11 · 0 |
| random | 1 | 12 · 2 · 0 · 0 · 0 · – · 0 |
| Qwen3-4B geometry only | 2 | 7 · 0 · 10 · – · 0 · – · 0 |
| Qwen3-4B named | 0 | 0 · 4 · 0 · – · 0 · – · 0 |
| Qwen2.5-7B geometry only | 0 | 4 · 1 · 4 · 0 · 0 · – · – |
| Qwen2.5-7B named | 2 | 12 · 0 · 11 · 0 · 0 · – · – |

### 6.2 What the rule found

A new strategy: spatula with stops on both sides, box turn 12/12 (33/36 over 3 seeds), versus the hand-made spatula + stop at 6/12 (20/36).

Its failure: both flip stops at the same edge, 0/12, versus the hand-made staged stops at 12/12.

### 6.3 What the LLMs did

- Neither ever picked the grasping gripper among screened designs (0 of 78), so neither solved the bar.
- Names help one model (Qwen2.5) and hurt the other (Qwen3).
- Validity: Qwen2.5 76/83 valid; Qwen3 69/69 valid but 45 needed numbers repaired. Qwen3's thinking hit its cap in 14/14 prompts.

### 6.4 The screen as a filter

The cheap screen is a reliable filter. Three screens plus one full run take about 25 min of CPU per proposer and task.

### 6.5 Rule-proposer limit (author note)

The rule proposer was not extended to the YCB tools.

### 6.6 Extended library (E1–E5 + YCB Y1–Y9), in progress

**Screens so far:**
- Qwen2.5 geometry only: 21 screened, 15 LP-feasible, 4 validated.
- Qwen2.5 named: 21, 13, 4.
- Random: 20, 12, 1.
- Qwen3: 27 screens queued (9 of 14 replies; the rest await the GPU).

**YCB choice rate:**
- Qwen2.5 picked a YCB tool in 8 of 42 screened designs (spatula, plate, skillet).
- Qwen3 in 9 of 27 (spoon, hammer, skillet, knife, screwdriver).
- Random in 12 of 20.

**YCB designs that screen LP-feasible:** spatula on box flip and the ball, skillet / hammer / fork on box tip, hammer on box turn, wrench on the tile. Only the skillet (random design, box tip) passed validation, and its full run got **0/12**.

**Full runs finished so far:**
- push + stop on box tip 4/12 (goal 12/12; lost on force), for both Qwen2.5 variants;
- spatula + wall on box flip 6/12 (Qwen2.5 geometry only).

So far the larger library has not produced a better student. More choice mainly adds designs that the screen rejects.

## 7. Caveats

- Single runs except the seeded cells.
- Simulation only.
- The teacher is a scripted program, force-limited, on 12 starts (students on 8 for oct28 perturbations).
- Ball and plate are confounded with the executor.
- Small local LLMs, one reply per task and variant.
- White-noise perception models.
- Box mass held fixed across sizes.

## 8. Next experiments

1. **Seeds:** 5 seeds for the box family; seeds for ball and plate; a non-box family (cylinder lying → standing).
2. **Placement sweep, second pass:** seeds, friction ×0.6, the flip's staged stop, the plate with walls on both sides.
3. **Collision-aware approach:** re-test the ball and plate with it to separate executor limits from physical boundaries.

**Do not build yet:** an iterative LLM designer, RL policies, new teachers, hardware.

## 9. Files

**Code:**
- `src/bdex/crt/design.py`: effectors, YCB library, fixtures, proposers.
- `scripts/crt/design_propose.py`, `scripts/crt/design_llm.py`.
- `scripts/crt/plan.py`: `--design`, `--screen-only`, `--sphere-frame`.
- `scripts/crt/perturb.py`: `--only ctl` / `ctl2`.
- `scripts/crt/teacher_perturb.py`, `scripts/crt/oct29_analysis.py`, `scripts/crt/oct29_videos.py`.
- `src/bdex/crt/tasks.py`: boundary families.
- `src/bdex/gct/effectors.py`: automatic YCB mounts.
- `scripts/gct/build_ycb_tools.py generic`.

**Data:**
- `results/crt/runs/<task>/<student>/<arm>_s<seed><tag>/`.
- `results/crt/design/`: designs, LLM prompts and raw replies, validity.
- `results/crt/teacher_perturb/`.
- `results/crt/oct29/analysis.json`.

**Videos:**
- 20 selected clips: `results/crt/media/oct29/`.
- Every run's nominal rollout: `results/crt/media/all/<task>/<student>__<run>.mp4`. 28 of 605 rendered; the rest are queued in `jobs/oct29_videos_all.txt` and need the GPU fix.

**Resume:** `jobs/RESUME_oct29.md`.
