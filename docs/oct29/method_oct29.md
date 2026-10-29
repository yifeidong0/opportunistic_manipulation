## Method: what oct29 adds

**In short:** the oct28 pipeline is unchanged (Appendix A), except for one planner fix (planner v3), so every number below comes from the same search → wrench LP → transition validation → CEM → 12 held-out starts. New this stage:
- automatic student designs (effector + fixtures) from four proposers;
- parametric task families for the boundary sweeps;
- re-simulated teacher perturbations;
- control-precision degradations of finished plans.

### Planner v3: slide into a fixture edge before tipping over it

The transition search proposes a tip over a fixture's top edge (a stop) only when the edge lies 0–3 cm ahead of the object. In planner v2 the pivot path rotated the object about that edge at once. When the edge was more than about 1 mm away, the object did not touch its own pivot, so the wrench LP rejected every contact.

This made the screen depend on a 1 mm placement detail:
- a stop 2 mm from the box made "tip over the stop" infeasible;
- the hand-made stop, 1 mm away, was feasible;
- a slide toward a stop ends 3 mm short, so "slide to the stop, then tip over it" was never feasible either.

v3 prepends a slide that closes the gap to 0.5 mm when it exceeds 1.5 mm, then pivots, as one action (`bdex.crt.planner.successors`). Hand-made stops sit 1 mm ahead, so their first actions are unchanged. Plans that reach a stop by a slide, or tip a task fixture's edge, can differ.

All hand-made students were re-planned with v3 (tag `_v3`) so that designs and hand students are compared under the same planner. The oct28 numbers stay on disk as v2.

### Student designs

A design is one effector plus 0–2 passive fixtures (`bdex.crt.design`).

**Effectors.** Proposers that must not see names get only the geometry:

| id | name (shown to llm_named only) | geometry given to every proposer |
|---|---|---|
| E1 | parallel gripper (grasp or push) | two flat fingers, closes on ≤ 8.9 cm, pushes with a 3.2 × 6.5 cm block, μ ≈ 1.0 |
| E2 | parallel gripper, push only | the closed finger block, no grasp |
| E3 | spatula | 20 cm shaft, 2.5 cm step down, flat plate 8 × 7 cm × 8 mm (its edge slides under an object), μ 0.55 |
| E4 | hook | 20 cm shaft (12 × 6 mm), 1.6 cm tip bent 90° pointing back to the wrist (pulls from the far side) |
| E5 | rod | straight 22 cm shaft, 8 mm square, pushes with its end or side |

**Fixtures.** Each fixture is an axis-aligned box standing on the surface under the object's start footprint. Its parameters are given in a frame centred on that footprint:
- **anchor [x, y]:** the larger component picks the side (+x far, −x near / robot side, ±y left / right); the other shifts the fixture along that side.
- **offset:** the gap to the footprint edge.
- **height** and **length**.

| type | thickness | offset | height | length |
|---|---|---|---|---|
| stop | 8 mm | 1–100 mm | 4–40 mm | 5–40 cm |
| wall | 3 cm | 1–120 mm | 4–20 cm | 10–50 cm |
| rail_pair | 2 cm (two rails, one each side of a lane; the anchor gives the lane direction) | 2–60 mm each side | 2–12 cm | 20–90 cm, starting 5 cm behind the object |

**Validity.** `design.clean` clips out-of-range numbers (recorded as repairs) and rejects unknown ids or types. `build_fixtures` rejects a fixture closer than 1 mm to the object's start pose or entirely within the robot base zone (x < −0.45 m). A fixture partly inside that zone is shortened.

**Proposers.** The budget is equal: each proposer's first 4 valid designs per task are screened.

- **roles (rule, no learning):** reads the teacher's physics description (`teacher_physics.describe_teacher`).
  - A pivot at a footprint edge becomes a stop at that edge (height 15 % of the object). For a pivot near the centre line, as for the rolling ball, the stop goes on the side of the travel direction.
  - A turn with no environment contact (in the air) becomes stops for sequential tip-overs.
  - A marginal release (COM within 5 mm of the support edge) becomes a wall.
  - A guided or long travel becomes rails.
  - Effectors are ranked by which hand contact they must reproduce, using geometry descriptors only: a force lifting from below → the thin plate; a pull toward the robot on the far half → the bent tip; contact > 12 cm high → long shafts; otherwise the gripper.
- **random:** uniform effector; 0, 1 or 2 fixtures; uniform type, side, position (±5 cm) and parameters. Invalid draws are redrawn.
- **llm_geom / llm_named:** a local language model gets:
  - the task and scene in numbers (object geometry, mass, friction, start footprint and support height, goal, task fixtures);
  - the teacher's full physics description (`teacher_physics.text`: constraints, transitions, hand wrench, environment weight share, profile over progress);
  - the effector library (geometry only, or geometry plus names);
  - the fixture types and ranges.

  It returns 6 designs as JSON with a one-sentence rationale each. Parsing, clipping and validation are the same as for every other proposer. The LLM never decides feasibility.

  Models (free and local, 8 GB laptop GPU, 4-bit NF4):
  - **Qwen3-4B-Thinking-2507 (tag q3):** thinking model, 4-bit NF4 (`lm_head` tied to the embeddings, fp16); temperature 0.6, top-p 0.95, top-k 20. Thinking is cut at 2000 tokens, then `</think>` appended and up to 1500 answer tokens (budget forcing).

    Qwen3-8B was tried first and does not fit on this 8 GB GPU next to the simulator workers (each holds a ~40 MB CUDA context):
    - with a 5000-token thinking budget, the KV cache of ~9k tokens ran out of memory, at about 5 tokens/s;
    - with 1000 tokens it still ran out of memory;
    - quantizing `lm_head` ran out of memory while loading it.
  - **Qwen2.5-7B-Instruct (tag q25):** no thinking mode; same sampling, up to 2500 answer tokens.

  Qwen3.5-9B was available but needs a newer torch / transformers stack than this machine's GPU env, so it was not used.
- **hand:** the hand-made students of oct28 (the reference; not budget-matched, all planned in full).

**Screen.** `plan.py --design D --screen-only` runs search, LP allocation and transition validation only, no CEM. The score is
2·[a sequence validated action by action] + (best fraction of validated actions) − 0.05·(number of actions):
- −0.5 if paths exist but no LP-feasible contacts;
- −1 if the search finds no resting-state path.

For each task and proposer, the best-screened design with score ≥ 0 is then planned in full (goal only, seed 0, pop 16 × 5, 12 held-out starts). A proposer whose 4 designs all score < 0 gets no full run for that task; it counts as a failure.

### Boundary families

Parametric variants of three base tasks, with goal-only planning (no teacher) and object mass fixed at the base value. Only geometry and friction vary (`bdex.crt.tasks._register_variants`).
- **Box tip:** box scaled ×0.6, ×0.8, ×1.0, ×1.25 (7.8–16.3 cm long; at ×0.6 every side fits the 8.9 cm jaw). Object material μ 0.1, 0.5, 1.0; PhysX averages it with the table's 0.5, giving pair friction 0.30, 0.50, 0.75. The wrench LP is told the pair value.
  - Students: gripper (grasp + push), gripper push only, push + stop, spatula.
- **Ball stairs:** two steps of 2, 3.5, 5 (the benchmark) or 6.5 cm; goal height scaled.
  - Students: push, push + rails, rod + rails.
- **Plate flip:** thickness 8 (benchmark), 16, 32 and 50 mm.
  - Students: gripper, push, push + stop, spatula.

### Hypothesis tests

- **H1, role substitution and its robustness cost.** The MANO teacher's program with its stored parameters is re-simulated on the students' 12 held-out starts under the students' perturbations:
  - friction ×0.6 / ×1.4, mass ×0.7 / ×1.3, start noise ×2;
  - `bdex.crt.hand.HandSim(mu_obj, mass_scale)`, `scripts/crt/teacher_perturb.py`.

  Neither teacher nor student re-plans. Student robustness comes from the oct28 perturbation runs (8 starts). The hand's drives are force-limited, so the students' 80 N rule is not applied to it.
- **H2, sequential for simultaneous.** The transition search is limited to 1 or 2 actions with resting states between them (`--depth`), against the depth-3 v3 re-run. Same students, starts and budget.
- **H3, connectivity.** Every oct29 run is placed by where it stops: no resting-state path; paths but no LP-feasible contact; feasible but no sequence validated action by action; a validated sequence. Each group is set against its held-out success, as is the number of goal-reaching sequences the search found.
- **H4, control precision.** Finished plans with ≥ 8/12 are re-executed on the same 12 starts. What the tracker sees or sends is degraded; the simulated object is not (`plan["degrade"]` in `bdex.gct.controller.run_episode`, `perturb.py --only ctl`):
  - seen object pose noise 5 mm / 3° and 10 mm / 6° per control step;
  - a constant 1 cm bias of the seen position;
  - no object feedback (the tracker sees its own reference);
  - action noise 30 % of the per-step limit;
  - start noise ×3.

  Plans are grouped by whether they use a student fixture (fixture force in > 5 % of held-out steps).
- **H5, resource-dependent boundary.** Best held-out success per task and resource level (goal-only planning, seed 0, any planner version, any proposer):
  - R0 gripper only;
  - R1 gripper + fixtures;
  - R2 one tool;
  - R3 tool + fixtures;
  - R4 tool changes (oct28 toolbox runs).

  The teacher's nominal success on the same starts is the reference.
- **Placement robustness (decisive experiment 2, first pass).** Grid designs (`results/crt/design/<task>/grid_*.json`, proposer "grid") are planned in full like every design:
  - box tip: closed-gripper push + one far stop, gap 1 / 5 / 10 / 20 / 40 mm × height 6 / 12 / 24 mm;
  - box turn: spatula + a stop on each side, the same gaps × height 8 / 16 mm;
  - plate: push or spatula + a 12 cm wall on the side the plate tipped toward in oct28, gap 5 / 20 / 50 / 100 mm.

  Grid designs are not a proposer: they are excluded from the equal-budget design comparison, but they count in the resource matrix (H5).
- **Extended tool library (YCB).** Nine scanned YCB objects are added as effectors Y1–Y9: spatula, fork, spoon, knife, flat screwdriver, hammer, adjustable wrench, skillet, plate.
  - **Collision:** slice hulls along the principal axis.
  - **Mount, derived from geometry:** handle = the thinner end, gripped 3 cm in; the thinnest direction of the far end faces up.
  - **Description given to proposers:** measured from the mesh.
  - **Proposers on this library:** Qwen2.5 (geometry only / named), Qwen3-4B-Thinking (thinking cut at 1000 tokens) and random, with the same equal budget and screen.

