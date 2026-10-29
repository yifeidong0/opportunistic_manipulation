> **Snapshot 2026-10-29 12:40 (all CPU experiments complete incl. YCB library)** — single-file text version of docs/oct29/REPORT.md (the web page has the same claims; videos are referenced by path and caption only).

# When Can Extrinsic Dexterity Replace Intrinsic Dexterity?

*Stage report oct29 (2026-10-29), branch contact-redistribution. Simulation only (SAPIEN / PhysX CPU). Every success number is held-out success over 12 noisy starts of one planned run (seed 0), unless stated otherwise; single runs per cell, no significance tests.*


**Executive verdict (two-minute read).**
- **Is the direction promising? Yes, as a boundary study, not as a transfer method.**
  - On box-like reorientation (tip 90°, flip 180°, turn), a parallel gripper alone fails (0/12). The same gripper reaches 12/12 once a hand's contact role moves to a passive stop or a tool.
  - The 0/12 → 12/12 contrast repeats over 3 seeds (gripper alone 0/36; push + stop 36/36 on tip and turn; staged stops 35/36 on flip).
  - A size × friction sweep (3 seeds per cell) shows a sharp grasp boundary at the jaw opening (36/36 → 0/36). The spatula covers every cell at ≥ 2/3; a stop tuned to one box size transfers poorly to other sizes. Two seed-0 contrasts did not repeat.
  - Two tasks stay out of reach at every resource level tried: the ball (an accessibility failure of the arm's approach) and the plate (no stable intermediate). The tile fails for every single effector and is reached only with a tool change.
- **Biggest novelty threat.** Shared grasping (Hou, Jia & Mason 2020) already states role substitution in planar form, and HiDex (Cheng et al. 2024) plans environment and robot contacts jointly. A language model proposing tools or designs that simulation checks is also published (VLMgineer 2026). What remains new is the *measured boundary*: which resources reach which task classes, and why the rest fail.
- **Main implementation risk.** Almost every cell is a single run, and seeds move cells by several starts (seed check). The executor's feedback turns pose noise into failures. The ball and plate results measure the executor as much as extrinsic dexterity.

**What this stage found:**
- **H1 – substitution keeps feasibility but costs robustness.** On the box tasks the MANO hand keeps 12/12 under every perturbation (robustness 1.00); the students that substitute its grasp keep 0.73–0.82, losing most at friction ×0.6. On the bar, where the student keeps the grasp, it keeps 0.95.
- **H2 – sequences replace in-air turns.** One tip over a stop replaces the hand's in-air turn (12/12 with a single action); the tile needs a two-tool sequence.
- **H3 – validated transitions predict success.** Runs with a sequence validated action by action average 0.65; LP-feasible ones without average 0.10.
- **H4 – fixtures absorb systematic error, not noise.** A 1 cm pose bias leaves fixture plans at 0.92 vs 0.68. Random pose noise hurts both, and plans run better blind than with noisy feedback.
- **Who designs the student.** At three screened designs per task, a ten-line rule from the teacher's contact roles solves 3 tasks, local LLMs (Qwen3-4B-Thinking, Qwen2.5-7B) 0–2, random draws 1. No proposer beats the hand-made students; tool names help one LLM and hurt the other. Adding nine scanned YCB tools to the library produced no better student: the LLMs rarely chose them, and only one YCB design passed physics validation (0/12 in full).

**Placement robustness (first pass of the next experiment, run at the end of this stage):** a stop works over a 2 cm band of gaps (1–20 mm) if it is low (≤ 12 mm, about 15 % of the box height). Taller stops have no plan.

**Next three experiments:** 5-seed boundary maps; the placement sweep's second pass (seeds, low friction, flip, plate with walls on both sides); a collision-aware approach to separate executor limits from physical boundaries on the ball and plate (Decisive experiments).


## Research question

**The falsifiable claim:** for a fixed set of tabletop tasks that a multi-finger hand solves, a parallel gripper plus at most one rigid tool and two passive fixtures solves a task *if and only if* three conditions hold:
1. Every contact role the hand used (support, pivot, drive, guide, hold in the air) can be held by the gripper, the tool or a fixture with a feasible contact wrench.
2. The resulting contact modes are connected by transitions through passively stable resting states.
3. No phase needs two independently controlled contacts at once.

The claim is falsified by a task that meets all three conditions and still fails in held-out physics, or by a success that breaks one of them.

**The broader vision** is not the claim tested here. It is that successful dexterous demonstrations can be translated into physically different contact strategies for simpler robots: a hand's intrinsic dexterity (actuated fingers) replaced by extrinsic dexterity (environment contacts, tools, sequences).

**Terms:**
- **Contact role:** what a contact does for the object.
- **Resting state:** the object at rest on its supports with no robot contact.
- **Resource level:** what the student has: gripper only, + fixtures, one tool, tool + fixtures, tool changes.

**The five working hypotheses** (each tested in Current evidence):
- **H1.** The hand's contact roles can be reassigned to passive contacts or tools without losing feasibility, but at a robustness cost.
- **H2.** Sequential operations through passively stable intermediate states can replace simultaneous multi-finger control.
- **H3.** What a gripper can do depends on whether its feasible contact modes are connected by reachable transitions, not on the modes alone.
- **H4.** Passive constraints lower the sensing, feedback and control precision a given robustness needs.
- **H5.** The reproducible fraction of tasks grows with tool and fixture resources, but some task classes stay out of reach because they need simultaneous control, an inaccessible contact, or an unreachable transition.

## Current evidence

**Conclusion:** the evidence supports H2, H3 and H5, supports H1 with a measured robustness cost, and supports H4 only for systematic error. Two of the seven benchmark tasks stay out of reach at every resource level:
- **Ball:** an accessibility failure of the arm's approach.
- **Plate:** no thickness up to 50 mm makes it reliable.

A third, the **tile**, fails for every single effector and is reached only with a tool change.

All numbers below are single runs (seed 0) with 12 held-out starts each, in simulation, except the 17 cells of the seed check (3 seeds).

| hypothesis | verdict | strongest evidence | what would overturn it |
|---|---|---|---|
| **H1** roles substitutable, robustness cost | supported for box-like reorientation | box tip / flip / turn: gripper alone 0/12 → 12/12 with a stop or a tool; hand robustness 1.00 vs substituting students 0.73–0.82 on the same perturbations, the gap at low friction; control: the bar student keeps the hand's grasp and keeps 0.95 | a student matching the hand under friction ×0.6 with ≥ 5 seeds |
| **H2** sequential replaces simultaneous | supported for the two in-air turns | box turn: one tip over a stop replaces the in-air turn (12/12 with one action); tile: only a two-tool sequence works (10/12); box flip needs a resting intermediate for every embodiment (no single-action plan) | a single-action student solving the tile, or the in-air turn failing with the stop |
| **H3** connectivity, not modes alone | supported | runs with a sequence validated action by action: mean success 0.65, 49 of 68 ≥ 6/12; LP-feasible but not validated: 0.10 (8 of 74); no path or no feasible contact: 0 of 23 | many validated runs failing held-out, or unvalidated ones succeeding |
| **H4** passive constraints lower the precision needed | partly: systematic error yes, random error no | 1 cm pose bias: fixture plans 0.92 vs 0.68 (bar insertion 12/12 → 0/12); pose noise 2 mm: 0.12 vs 0.38; start noise ×3: 0.47 vs 0.82 | the same comparison with correlated noise and more plans per group |
| **H5** resource-dependent boundary | supported | box size × friction (3 seeds per cell): grasp has a sharp boundary at the jaw opening (32–36/36 → 0/36), the spatula covers all 8 cells at ≥ 24/36, a fixed stop works only near its design size; ball and plate unreachable at every resource level; R0 → R1 / R2 gains repeat over 3 seeds (0/36 → 35–36/36) | a resource level that solves the ball or plate after the approach is made collision-aware |

The sections below give each claim with its table. Design proposers (rules, random, two local LLMs) and planner v3 follow after the hypotheses.

### H5: what each resource level reaches

| task / resources | MANO hand (teacher) | R0 gripper only | R1 gripper + fixtures | R2 one tool | R3 one tool + fixtures | R4 tool changes (toolbox) |
|---|---|---|---|---|---|---|
| box tip 90° | 12/12 | 0/12 | 12/12 | 12/12 | 8/12 | – |
| box flip 180° | 12/12 | 0/12 | 12/12 | 12/12 | 10/12 | – |
| box turn (in air) | 12/12 | 0/12 | 12/12 | – | 12/12 | – |
| ball up stairs | 3/12 | 0/12 | 0/12 | 0/12 | 0/12 | – |
| tile slot to slot | 12/12 | 0/12 | 0/12 | 0/12 | 0/12 | 10/12 |
| bar upright in tube | 12/12 | 12/12 | 11/12 | – | – | – |
| plate flip | 9/12 | 0/12 | 0/12 | – | 0/12 | 0/12 |

*Best held-out success per resource level (goal-only planning, seed 0, any planner version, any proposer or placement-grid design; hover for the run).*

### Seed check: are the key cells repeatable?

**Conclusion: the main contrasts repeat across seeds; one boundary claim from seed 0 does not, and several cells vary by half their starts.**

Seeds 1 and 2 were run for the 17 cells the conclusions rest on.

**Repeatable.**
- **The gripper alone** fails all three box tasks in every seed (0/36 each).
- **The stop-based students succeed in every seed:** push + stop tips the box 36/36 and turns it 36/36; push + two staged stops flip it 35/36.
- **The spatula** tips the box 35/36.
- **Grasping the ×0.8 box** works 36/36.

The headline "0/12 → 12/12 once a contact role moves to a stop or a tool" is therefore not a single-run effect.

**Not repeatable.** On the benchmark box at low friction (pair 0.30), the spatula had 0/12 in seed 0 but **12/12 in seeds 1 and 2** (pooled 24/36). The stop's pooled result there is 20/36. The seed-0 contrast "the stop holds the pivot where the spatula slides" is withdrawn: at low friction both work in some seeds and the stop is not better.

**Variable cells:**
- spatula + stop on box tip: 8, 4, 10/12;
- the same on the turn: 6, 4, 10/12;
- spatula flip: 12, 7, 7/12.

Differences of this size between single-run cells elsewhere in this report (design comparisons, boundary cells) should be read as noise.

The box boundary family was afterwards re-run with seeds 1–2 in every cell. Its heat tables show the pooled counts, and the boundary text uses them. Seed 0 alone had also overstated the stop on the ×1.25 box at low friction (12/12; then 0 and 0).

| task | student | seed 0 | seed 1 | seed 2 | pooled | runs with ≥ 6/12 |
|---|---|---|---|---|---|---|
| box tip 90° | closed-jaw pushes, open table | 0/12 | 0/12 | 0/12 | 0/36 = 0.00 | 0/3 |
| box tip 90° | closed-jaw pushes, 12 mm stop beyond the far side | 12/12 | 12/12 | 12/12 | 36/36 = 1.00 | 3/3 |
| box tip 90° | mounted spatula, open table | 12/12 | 12/12 | 11/12 | 35/36 = 0.97 | 3/3 |
| box tip 90° | mounted spatula, 12 mm stop | 8/12 | 4/12 | 10/12 | 22/36 = 0.61 | 2/3 |
| box flip 180° | closed-jaw pushes, open table | 0/12 | 0/12 | 0/12 | 0/36 = 0.00 | 0/3 |
| box flip 180° | closed-jaw pushes, two 12 mm stops (staged) | 12/12 | 11/12 | 12/12 | 35/36 = 0.97 | 3/3 |
| box flip 180° | mounted spatula, open table | 12/12 | 7/12 | 7/12 | 26/36 = 0.72 | 3/3 |
| box flip 180° | mounted spatula, 12 mm stop | 10/12 | 10/12 | 7/12 | 27/36 = 0.75 | 3/3 |
| box turn (in air) | closed-jaw pushes, open table | 0/12 | 0/12 | 0/12 | 0/36 = 0.00 | 0/3 |
| box turn (in air) | closed-jaw pushes, 12 mm stop beyond the far side | 12/12 | 12/12 | 12/12 | 36/36 = 1.00 | 3/3 |
| box turn (in air) | mounted spatula, 12 mm stop | 6/12 | 4/12 | 10/12 | 20/36 = 0.56 | 2/3 |
| box_tip, box x1.00, object friction 0.1 | closed-jaw pushes, 12 mm stop beyond the far side | 9/12 | 7/12 | 4/12 | 20/36 = 0.56 | 2/3 |
| box_tip, box x1.00, object friction 0.1 | mounted spatula, open table | 0/12 | 12/12 | 12/12 | 24/36 = 0.67 | 2/3 |
| box_tip, box x0.80, object friction 0.5 | jaw (push + grasp), open table | 12/12 | 12/12 | 12/12 | 36/36 = 1.00 | 3/3 |
| box_tip, box x1.00, object friction 0.5 | jaw (push + grasp), open table | 0/12 | 0/12 | 0/12 | 0/36 = 0.00 | 0/3 |
| box tip 90° | design roles_0 | 12/12 | 12/12 | 12/12 | 36/36 = 1.00 | 3/3 |
| box turn (in air) | design roles_0 | 12/12 | 9/12 | 12/12 | 33/36 = 0.92 | 3/3 |

### Boundary sweeps: when the substitution fails

**Conclusion: on the box family the boundary is set mainly by geometry. Grasping has a sharp size boundary (the jaw opening); the spatula covers every cell at ≥ 2/3 over three seeds; a fixed stop works only near the box size it was made for. Friction mattered less than seed 0 suggested.** The ball and plate families show the other side of the boundary:
- the ball fails at every step height, because the arm knocks it during its approach (accessibility);
- the plate fails at every thickness, because the strategy needs an intermediate rest that is barely stable.

**Box tip, size × friction (pooled over 3 seeds, n = 36 per cell; per-seed counts on hover).** The benchmark box is ×1.00 at pair friction 0.50.
- **The gripper alone (grasp + push)** has the sharpest boundary: it works exactly when a box side fits the 8.9 cm jaw. ×0.6 and ×0.8 give 32–36/36 at both frictions (it grasps and turns the box); ×1.0 and ×1.25 give **0/36**. This is the one place where the simple gripper does what the hand does, with the same contact roles: a grasp.
- **The spatula is the most general resource:** 24–35/36 in every one of the eight cells, the only student that never drops below two thirds.
- **Push + stop (a fixed 12 mm stop)** is reliable only near the size it was made for: 36/36 on the benchmark box, 20/36 there at low friction, 12/36 on the ×1.25 box. On the small boxes it gets 0–14/36, where the 12 mm stop is a large share of the box's 5–7 cm height. Seed 0 alone had suggested 12/12 on the ×1.25 box at low friction; the other two seeds gave 0.
- **Plain pushing** never tips the benchmark or the large box (0–5/36). It tips the two smallest boxes only at low friction (25/36 and 13/36), where they slide and topple rather than pivot.

So no fixed resource is best everywhere. Grasping wins where it applies, and the spatula is second-best almost everywhere. A fixture tuned for one object size transfers poorly to other sizes, while the placement sweep shows it tolerates a 2 cm placement error at its own size.

**Ball up two steps, step height.** At **2 cm** steps (the benchmark is 5 cm), plain push, push + rails and rod + rails reach 0/12, 0/12 and 1/12. A 2 cm step needs only about 3 N of horizontal push at the ball's centre, so height is not the limit. The traces show why: in every ball run, the ball is displaced during the free-space *approach*, before the planned contact (up to 70 cm sideways; 2–4 cm with the rails). The 28 cm ball starts with its back 12 cm from the robot base, so the arm must reach between the base and the ball.

Two further findings:
- A second candidate cause was tested and ruled out: the climb reference rolls the ball by more than 100°, so a push point anchored in the object frame turns with it. Planning and executing the robot contact in a non-rolling frame (`plan.py --sphere-frame`) gave an LP-feasible climb but still **0/12**, all stalls after the same approach displacement.
- The ball is therefore an **accessibility** failure of this scene and executor (no collision-aware approach), not a contact-role failure. The MANO teacher itself reaches only 3/12 here.

**Plate flip, thickness.** **No thickness up to 50 mm makes the plate flippable** for any student: the best cell is push + stop at 16 mm with 1/12 (goal reached 3/12, the rest above 80 N). The spatula and the stop have no LP-feasible contact at 8 mm.

The plans are two 90° tips over the plate's long edge. In between, the plate rests on an edge 0.8–5 cm wide while it stands 15 cm tall.

*Author inference:* this intermediate is a resting state in the planner's static check but barely stable in physics, so the second tip starts from a toppling plate. The plate is where H2's precondition (a passively stable intermediate) fails. The teacher instead pivots the plate 180° in one continuous motion over the platform edge, supporting it with the palm (support and drive at once). This is the clearest candidate for a task class that needs simultaneous control. A wall to lean the plate against, which would make the intermediate stable, was proposed only by the language models (gap 15–20 mm) and did not work at that placement. The placement sweep (experiment 2) should test it properly.

**gripper (grasp + push)** (pooled over the seeds run: 3 seeds per cell = n 36; hover for the per-seed counts)

| box size / friction | μ_obj 0.1 (pair 0.30) | μ_obj 0.5 (pair 0.50) |
|---|---|---|
| box ×0.60 (7.8 × 5.7 × 5.1 cm) | 36/36 | 36/36 |
| box ×0.80 (10.4 × 7.6 × 6.8 cm) | 32/36 | 36/36 |
| box ×1.00 (13.0 × 9.5 × 8.5 cm) | 0/36 | 0/36 |
| box ×1.25 (16.2 × 11.9 × 10.6 cm) | 0/36 | 0/36 |

**gripper, push only** (pooled over the seeds run: 3 seeds per cell = n 36; hover for the per-seed counts)

| box size / friction | μ_obj 0.1 (pair 0.30) | μ_obj 0.5 (pair 0.50) |
|---|---|---|
| box ×0.60 (7.8 × 5.7 × 5.1 cm) | 25/36 | 0/36 |
| box ×0.80 (10.4 × 7.6 × 6.8 cm) | 13/36 | 0/36 |
| box ×1.00 (13.0 × 9.5 × 8.5 cm) | 0/36 | 0/36 |
| box ×1.25 (16.2 × 11.9 × 10.6 cm) | 0/36 | 5/36 |

**push + stop** (pooled over the seeds run: 3 seeds per cell = n 36; hover for the per-seed counts)

| box size / friction | μ_obj 0.1 (pair 0.30) | μ_obj 0.5 (pair 0.50) |
|---|---|---|
| box ×0.60 (7.8 × 5.7 × 5.1 cm) | 0/36 | 14/36 |
| box ×0.80 (10.4 × 7.6 × 6.8 cm) | 1/36 | 1/36 |
| box ×1.00 (13.0 × 9.5 × 8.5 cm) | 20/36 | 36/36 |
| box ×1.25 (16.2 × 11.9 × 10.6 cm) | 12/36 | 12/36 |

**spatula** (pooled over the seeds run: 3 seeds per cell = n 36; hover for the per-seed counts)

| box size / friction | μ_obj 0.1 (pair 0.30) | μ_obj 0.5 (pair 0.50) |
|---|---|---|
| box ×0.60 (7.8 × 5.7 × 5.1 cm) | 25/36 | 32/36 |
| box ×0.80 (10.4 × 7.6 × 6.8 cm) | 27/36 | 26/36 |
| box ×1.00 (13.0 × 9.5 × 8.5 cm) | 24/36 | 35/36 |
| box ×1.25 (16.2 × 11.9 × 10.6 cm) | 29/36 | 29/36 |

**ball up two steps (28 cm ball)**

| student / step height | 2 cm steps | 3.5 cm steps | 5 cm steps | 6.5 cm steps |
|---|---|---|---|---|
| gripper, push only | 0/12 | 0/12 | 0/12 | 0/12 |
| push + rails | 0/12 | 0/12 | 0/12 | 0/12 |
| rod + rails | 1/12 | 0/12 | 0/12 | 0/12 |

**plate flip on a platform (20 × 15 cm plate)**

| student / thickness | 8 mm | 16 mm | 32 mm | 50 mm |
|---|---|---|---|---|
| gripper (grasp + push) | 0/12 | 0/12 | 0/12 | 0/12 |
| gripper, push only | 0/12 | 0/12 | 0/12 | 0/12 |
| push + stop | no plan | 1/12 | 0/12 | 0/12 |
| spatula | no plan | 0/12 | 0/12 | 0/12 |

### H1: substitution keeps feasibility; does it cost robustness?

**Conclusion: supported where a substitute exists, and the robustness cost is real.** On the three box tasks:
- the MANO hand's program keeps 12/12 under every perturbation (robustness 1.00);
- the students that replace its contact roles with a stop, a spatula or a hook keep 0.62–0.85 (per plan; 0.73–0.82 averaged per task).

Where it is measured (box tasks: H5 table), feasibility survives the substitution. Robustness does not.

**Where the cost sits: low friction.** At friction ×0.6:
- box tip: the hand keeps 12/12; the students fall to 0–4/8 (push + stop 4/8, spatula 2/8, hook 1/8);
- box flip: the hook student is the exception (7/8), but its spatula + stop counterpart drops to 1/8.

**Interpretation (author inference):** the hand holds the box between palm and fingers, an internal squeeze. A single pushing contact plus a passive stop cannot produce that; it relies on friction at the pivot, so less friction means slipping instead of tipping.

**Caveats:**
- The teacher is a scripted program optimised in the same simulator. Its drives are force-limited, so the students' 80 N rule does not apply to it.
- The teacher was re-simulated on 12 starts; most student plans were perturbed on 8 starts (oct28).
- Only the five perturbations both can take part in are averaged (friction, mass, start noise); the contact offsets have no hand counterpart.
- One plan per student, no re-planning on either side.

**Where H1 cannot be tested:**
- **Ball, plate:** the hand itself is fragile: the ball 3/12 nominal and 0.12 robustness; the plate 0.62, and 0/12 at friction ×0.6. No student has a working plan to compare.
- **Bar:** only the gripper solves it (12/12), with the same contact pattern as the hand (a grasp), so there is no substitution to test.

**The bar as a control.** The bar is the one task where the student *keeps* the hand's role (a grasp carries and inserts the bar). Its robustness is **0.95** against the hand's 1.00 (11–12/12 under every perturbation, including friction ×0.6). The box students, which *replace* the hand's grasp with a push plus a stop or a tool, keep 0.73–0.82 on average. The robustness cost goes with the substitution, not with the robot or the executor as such. This is one plan per task, so it is a direction, not a measured effect size.

| task | teacher (MANO hand) nominal | teacher robustness | students' robustness (goal arm, nominal ≥ 75 %): mean [min, max] (n plans) | most robust student |
|---|---|---|---|---|
| box tip 90° | 12/12 | 1.00 | 0.79 [0.72, 0.82] (3) | spatula_table 0.82 |
| box flip 180° | 12/12 | 1.00 | 0.73 [0.62, 0.85] (4) | hook_table 0.85 |
| box turn (in air) | 12/12 | 1.00 | 0.82 [0.82, 0.82] (1) | push_stop 0.82 |
| ball up stairs | 3/12 | 0.12 | no student with a nominal plan | – |
| tile slot to slot | 12/12 | 0.73 | no student with a nominal plan | – |
| bar upright in tube | 12/12 | 1.00 | 0.95 [0.95, 0.95] (1) | jaw_table 0.95 |
| plate flip | 9/12 | 0.62 | no student with a nominal plan | – |

::: details Per-perturbation results: teacher vs every student
| task | perturbation | teacher | students (goal arm)
|---|---|---|---|
| box tip 90° | none | 12/12 | hook_table 8/8, push_stop 8/8, rod_stop 0/8, spatula_stop 8/12, spatula_table 8/8 |
| box tip 90° | friction_x0.6 | 12/12 | hook_table 1/8, push_stop 4/8, rod_stop 0/8, spatula_stop 0/12, spatula_table 2/8 |
| box tip 90° | friction_x1.4 | 12/12 | hook_table 7/8, push_stop 7/8, rod_stop 0/8, spatula_stop 4/12, spatula_table 8/8 |
| box tip 90° | mass_x0.7 | 12/12 | hook_table 8/8, push_stop 8/8, rod_stop 0/8, spatula_stop 11/12, spatula_table 7/8 |
| box tip 90° | mass_x1.3 | 12/12 | hook_table 7/8, push_stop 8/8, rod_stop 0/8, spatula_stop 9/12, spatula_table 8/8 |
| box tip 90° | noise_x2 | 12/12 | hook_table 6/8, push_stop 6/8, rod_stop 0/8, spatula_stop 5/12, spatula_table 8/8 |
| box flip 180° | none | 12/12 | hook_table 7/8, push_stops 8/8, spatula_stop 7/8, spatula_table 12/12 |
| box flip 180° | friction_x0.6 | 12/12 | hook_table 7/8, push_stops 5/8, spatula_stop 1/8, spatula_table 2/12 |
| box flip 180° | friction_x1.4 | 12/12 | hook_table 4/8, push_stops 0/8, spatula_stop 6/8, spatula_table 11/12 |
| box flip 180° | mass_x0.7 | 12/12 | hook_table 7/8, push_stops 8/8, spatula_stop 8/8, spatula_table 11/12 |
| box flip 180° | mass_x1.3 | 12/12 | hook_table 8/8, push_stops 6/8, spatula_stop 6/8, spatula_table 12/12 |
| box flip 180° | noise_x2 | 12/12 | hook_table 8/8, push_stops 6/8, spatula_stop 5/8, spatula_table 12/12 |
| box turn (in air) | none | 12/12 | push_stop 8/8, spatula_stop 6/12 |
| box turn (in air) | friction_x0.6 | 12/12 | push_stop 4/8, spatula_stop 6/12 |
| box turn (in air) | friction_x1.4 | 12/12 | push_stop 7/8, spatula_stop 0/12 |
| box turn (in air) | mass_x0.7 | 12/12 | push_stop 8/8, spatula_stop 7/12 |
| box turn (in air) | mass_x1.3 | 12/12 | push_stop 8/8, spatula_stop 5/12 |
| box turn (in air) | noise_x2 | 12/12 | push_stop 6/8, spatula_stop 4/12 |
| ball up stairs | none | 3/12 | – |
| ball up stairs | friction_x0.6 | 2/12 | – |
| ball up stairs | friction_x1.4 | 0/12 | – |
| ball up stairs | mass_x0.7 | 0/12 | – |
| ball up stairs | mass_x1.3 | 1/12 | – |
| ball up stairs | noise_x2 | 4/12 | – |
| tile slot to slot | none | 12/12 | – |
| tile slot to slot | friction_x0.6 | 0/12 | – |
| tile slot to slot | friction_x1.4 | 8/12 | – |
| tile slot to slot | mass_x0.7 | 12/12 | – |
| tile slot to slot | mass_x1.3 | 12/12 | – |
| tile slot to slot | noise_x2 | 12/12 | – |
| bar upright in tube | none | 12/12 | jaw_table 12/12 |
| bar upright in tube | friction_x0.6 | 12/12 | jaw_table 11/12 |
| bar upright in tube | friction_x1.4 | 12/12 | jaw_table 12/12 |
| bar upright in tube | mass_x0.7 | 12/12 | jaw_table 11/12 |
| bar upright in tube | mass_x1.3 | 12/12 | jaw_table 12/12 |
| bar upright in tube | noise_x2 | 12/12 | jaw_table 11/12 |
| plate flip | none | 9/12 | – |
| plate flip | friction_x0.6 | 0/12 | – |
| plate flip | friction_x1.4 | 10/12 | – |
| plate flip | mass_x0.7 | 9/12 | – |
| plate flip | mass_x1.3 | 10/12 | – |
| plate flip | noise_x2 | 8/12 | – |

:::

### H2: sequential actions instead of simultaneous control

**Conclusion: supported for the two in-air turns. For the box flip, the student and the teacher are both sequential, so it says nothing about H2.**

**What the teacher does in the air.** In two tasks the hand holds the object with no environment contact while turning it. These are "simultaneous" in the hypothesis's sense, because the hand supports and drives at once:
- box turn: teacher phases `manip:drive` / `manip:support` only, 2.2–9.0 s;
- tile flip between the slots: 6.1–10.0 s and 12.3–16.3 s.

**How the students replace it:**
- **Box turn in the air.** The student replaces the whole in-air turn by *one* tip over a stop: closed-gripper push + stop, **12/12** with a single action allowed (table below). The stop takes over the hand's support role and the pivot happens on the table. The rule-proposed spatula + two stops design does the same (12/12, design section).
- **Tile.** No single-effector student turns the tile (0/12 for every hand-made, rule, random and LLM design). Only a *sequence* with a tool change works: spatula pulls it out, the tile rests, the hook pushes it in (oct28 toolbox run 10/12, 21/60 over five runs). The in-air turn becomes several actions separated by passively stable rests, plus an effector change.

**Box flip (180°).** No student has a plan with one action (all "no plan"); two actions with a resting state between them reach 6–12/12. But the teacher also flips the box in two tips with a rest between them (`table:support` alone at 5.1–7.8 s). So this task shows that 180° needs an intermediate rest for *every* embodiment here, not that a sequence replaces simultaneity.

**Run-to-run variance.** Box tip with the spatula is 12/12 at depth 1 and 3 but 7/12 at depth 2, with the *same* one-tip sequence chosen in all three. The difference is CEM and robust-selection variance between runs, a reminder that every cell here is a single run.

| task — student / max. actions | 1 action | 2 actions | 3 actions |
|---|---|---|---|
| box flip 180° — closed-jaw pushes, two 12 mm stops (staged) | no plan | 12/12 | 12/12 |
| box flip 180° — closed-jaw pushes, 12 mm stop beyond the far side | no plan | 6/12 | 5/12 |
| box flip 180° — mounted spatula, open table | no plan | 6/12 | 12/12 |
| box flip 180° — mounted hook, open table | no plan | 10/12 | 10/12 |
| box tip 90° — closed-jaw pushes, 12 mm stop beyond the far side | 12/12 | 12/12 | 12/12 |
| box tip 90° — mounted spatula, open table | 12/12 | 7/12 | 12/12 |
| box tip 90° — mounted hook, open table | 10/12 | 12/12 | 12/12 |
| box turn (in air) — closed-jaw pushes, 12 mm stop beyond the far side | 12/12 | 12/12 | 12/12 |
| bar upright in tube — jaw (push + grasp), open table | 11/12 | 10/12 | 12/12 |

*Held-out success with the transition search limited to 1, 2 or 3 actions (resting states between actions); depth 3 = the main protocol (planner v3 re-run, or the oct28 run for students without fixtures, which v3 does not change).*

### H3: connectivity of contact modes

**Conclusion: supported.** Whether the search finds a chain of resting states that physics confirms *action by action* predicts held-out success far better than whether contacts are wrench-feasible.

Across every oct29 seed-0 run (planner v3 re-runs, depth sweeps, boundary families, designs, placement grid):
- Runs that stop at **"LP-feasible contacts but no sequence validated action by action"** average **0.10** held-out success (74 runs, 8 reach ≥ 6/12).
- Runs with **a fully validated sequence** average **0.65** (68 runs, 49 reach ≥ 6/12).
- With **no resting-state path**, or paths but no LP-feasible contact, there is nothing to execute (23 runs).

The cheap design screen shows the same split: all 18 fully planned designs without a validated sequence reached 0/12, and the 14 with one averaged 0.61 (screen-calibration table in the design section).

So feasible contact *modes* are not enough. What matters is that the transitions between them are reachable in physics with the student's contacts: each tip lands where the next one can start, and each slide stops where the next pivot is.

The number of goal-reaching sequences the search finds is a weaker signal. Runs with 1–3 sequences and runs with 4–19 do not differ in a useful way (second table). The many sequences of a richly connected search space are often variants of the same unreliable transition.

**Caveat:** the groups are not controlled. A run lands in a group through its task, student and design, so the funnel shows association, not cause. The depth sweep (H2) is the controlled version for one variable.

| where the run stops | runs | runs with ≥ 1/12 | runs with ≥ 6/12 | mean held-out success |
|---|---|---|---|---|
| no resting-state path to the goal (search) | 4 | 0 | 0 | 0.00 |
| paths exist, no LP-feasible contacts | 19 | 0 | 0 | 0.00 |
| LP-feasible, no sequence validated action by action | 89 | 11 | 8 | 0.08 |
| a fully validated sequence | 74 | 65 | 49 | 0.62 |

| goal-reaching sequences found by the search | runs | mean held-out success | with ≥ 6/12 |
|---|---|---|---|
| 0 | 4 | 0.00 | 0 |
| 1–3 | 91 | 0.31 | 29 |
| 4–19 | 77 | 0.26 | 23 |
| ≥ 20 | 14 | 0.35 | 5 |

### H4: do passive constraints lower the precision needed?

**Conclusion: partly supported, and in a different form than stated.** A passive constraint absorbs *systematic* error but not *random* error.

Ten plans with ≥ 8/12 were re-executed on the same 12 starts with degraded perception or actuation; the simulated object stays nominal.

**Systematic error: fixtures help.** With the seen object position off by a constant 1 cm:
- plans that push the box against a stop or into staged stops keep 0.92 on average (push + stop 12/12, push + two stops 12/12, turn-in-air push + stop 12/12);
- plans without a fixture keep 0.68.

The clearest case without a fixture is the bar inserted into its 4.4 cm receptacle by a grasp: 12/12 nominal, **0/12** with the 1 cm bias. Nothing passive guides it into the hole.

**Random error: fixtures do not help.** Fixture plans are no more tolerant of per-step pose noise:
- 2 mm / 1°: 0.12 vs 0.38 without a fixture;
- action noise 10 %: 0.37 vs 0.47.

They are *less* tolerant of ×3 start noise (0.47 vs 0.82). The stop sits where the nominal start needs it, so a box starting 3 cm off meets it at the wrong place or not at all.

**The larger, unplanned finding:** most plans work *without any object feedback*. The tracker sees only its own reference: 6 of 10 plans keep 12/12, two keep 6–8/12, and two collapse (hook flip, spatula + stop tip: 0/12); 0.73 vs 0.70 by group. Yet pose noise of 5 mm / 3° per control step destroys nearly all of them (0–3/12; bar 6/12). So the executor's feedback paths (re-anchoring at segment starts, lag compensation, contact recovery) turn sensor noise into failures. On a real robot, either filter the object pose or run these quasi-static plans open-loop with a passive constraint that removes the systematic part.

**Caveats:**
- 5 plans per group, one task family (boxes) plus the bar.
- The grouping is by measured fixture contact, not by design.
- The noise models are white per-step noise; real perception noise is correlated, which would be closer to the bias condition.

| group | plans | nominal | pose noise 1 mm / 0.5° | pose noise 2 mm / 1° | pose noise 5 mm / 3° | pose noise 10 mm / 6° | pose bias 1 cm | no object feedback | action noise 10 % | action noise 30 % | start noise ×3 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| uses a fixture (fixture contact > 5 %) | 5 | 0.90 | 0.58 | 0.12 | 0.05 | 0.00 | 0.92 | 0.73 | 0.37 | 0.05 | 0.47 |
| no fixture | 5 | 0.97 | 0.57 | 0.38 | 0.15 | 0.03 | 0.68 | 0.70 | 0.47 | 0.15 | 0.82 |

| plan / condition | nominal | pose noise 1 mm / 0.5° | pose noise 2 mm / 1° | pose noise 5 mm / 3° | pose noise 10 mm / 6° | pose bias 1 cm | no object feedback | action noise 10 % | action noise 30 % | start noise ×3 |
|---|---|---|---|---|---|---|---|---|---|---|
| bar upright in tube — jaw_table | 12/12 | 11/12 | 10/12 | 6/12 | 1/12 | 0/12 | 6/12 | 11/12 | 7/12 | 11/12 |
| box flip 180° — hook_table | 10/12 | 7/12 | 0/12 | 2/12 | 0/12 | 9/12 | 0/12 | 5/12 | 0/12 | 9/12 |
| box flip 180° — push_stops (fixture contact 77 %) | 12/12 | 3/12 | 0/12 | 0/12 | 0/12 | 12/12 | 12/12 | 0/12 | 0/12 | 3/12 |
| box flip 180° — spatula_stop (fixture contact 22 %) | 10/12 | 11/12 | 6/12 | 3/12 | 0/12 | 11/12 | 8/12 | 8/12 | 3/12 | 5/12 |
| box flip 180° — spatula_table | 12/12 | 7/12 | 1/12 | 0/12 | 0/12 | 11/12 | 12/12 | 0/12 | 0/12 | 11/12 |
| box tip 90° — hook_table | 12/12 | 0/12 | 0/12 | 0/12 | 0/12 | 10/12 | 12/12 | 0/12 | 0/12 | 7/12 |
| box tip 90° — push_stop (fixture contact 60 %) | 12/12 | 7/12 | 0/12 | 0/12 | 0/12 | 12/12 | 12/12 | 5/12 | 0/12 | 8/12 |
| box tip 90° — spatula_stop (fixture contact 75 %) | 8/12 | 7/12 | 1/12 | 0/12 | 0/12 | 8/12 | 0/12 | 4/12 | 0/12 | 4/12 |
| box tip 90° — spatula_table | 12/12 | 9/12 | 12/12 | 1/12 | 1/12 | 11/12 | 12/12 | 12/12 | 2/12 | 11/12 |
| box turn (in air) — push_stop (fixture contact 60 %) | 12/12 | 7/12 | 0/12 | 0/12 | 0/12 | 12/12 | 12/12 | 5/12 | 0/12 | 8/12 |

*Each row: one finished plan re-executed on the same 12 held-out starts with what the tracker sees or sends degraded (the simulated object is nominal). Fixture contact: share of held-out steps with a student-fixture force.*

### Placement robustness: how large is the set of working fixtures?

**Conclusion: the stop substitution is not a knife-edge. A stop works over a 2 cm band of placements but only below a height limit. The plate wall test is inconclusive.**

This is decisive experiment 2, run at the end of this stage on single seeds. Each cell is one full plan (goal only, seed 0) with the fixture placed as the row and column say; the effector and the rest of the pipeline are unchanged.

**Box tip, push + stop:**
- **Low stops (6 and 12 mm, i.e. 7–14 % of the box's 8.5 cm height) work at every gap from 1 to 20 mm:** 10–12/12, with one 0/12 outlier at 5 mm / 12 mm amid 12/12 neighbours (read as run variance, see the seed check).
- At a 40 mm gap they degrade (8/12, 2/12): the box has to be pushed 4 cm before it reaches the stop.
- **A 24 mm stop has no feasible plan at any gap:** tipping over it needs more torque than the LP allows within the push limit.

**Box turn, spatula + a stop on each side:**
- **8 mm stops work at every gap from 1 to 20 mm (11–12/12)** and drop to 6/12 at 40 mm.
- 16 mm stops have no plan up to 20 mm, and 6/12 at 40 mm.

**What this means for the go criterion** ("working region ≥ 1 cm wide in offset at nominal friction"): **go**. The working region is about 2 cm wide in gap for both tasks, bounded above in height at roughly 15 % of the object's height. A role handed to a fixture survives a centimetre-scale placement error, consistent with H4's finding that stops absorb systematic error.

**Plate, a 12 cm wall on the side the plate tipped toward in oct28: inconclusive.**
- With the wall in place, the planner tipped the plate the *other* way in every run (a chained 180° tip away from the wall), so the lean-against-wall rest was never used.
- Push: 0/12 at 20–100 mm; no plan at 5 mm. Spatula: no plan at any gap.
- Testing H2's precondition on the plate needs walls on both sides, or a search that seeks the leaning rest.

**Box tip, closed-gripper push + one stop beyond the far edge** (hand-made student: 1 mm, 12 mm)

| stop gap / height | height 6 mm | height 12 mm | height 24 mm |
|---|---|---|---|
| gap 1 mm | 11/12 | 12/12 | no plan |
| gap 5 mm | 10/12 | 0/12 | no plan |
| gap 10 mm | 12/12 | 12/12 | no plan |
| gap 20 mm | 10/12 | 11/12 | no plan |
| gap 40 mm | 8/12 | 2/12 | no plan |

**Box turn (in air), spatula + a stop on each side** (the rule design: 2 mm, 8 mm)

| stop gap / height | height 8 mm | height 16 mm |
|---|---|---|
| gap 1 mm | 12/12 | no plan |
| gap 5 mm | 12/12 | no plan |
| gap 10 mm | 12/12 | no plan |
| gap 20 mm | 11/12 | no plan |
| gap 40 mm | 6/12 | 6/12 |

**Plate flip, a 12 cm wall on the side the plate tips toward** (a resting place for the plate standing on its edge)

| wall gap / effector | E2 push | E3 spatula |
|---|---|---|
| wall gap 5 mm | no plan | no plan |
| wall gap 20 mm | 0/12 | no plan |
| wall gap 50 mm | 0/12 | no plan |
| wall gap 100 mm | 0/12 | no plan |

### Who designs the student: rules, random, or a language model

**Conclusion: at an equal budget of three screened designs per task, no automatic proposer beats the hand-made students, and the language models do not beat a ten-line rule.**

Tasks solved (≥ 6/12, out of 7):
- rule proposer: **3**;
- local LLMs: 0–2 depending on model and variant;
- random draws: 1;
- the curated hand-made students: 4.

Every proposer fails the same three tasks (ball, tile, plate). The proposers differ only on the box tasks and the bar.

**What the rule proposer gets right and wrong.**
- **Right:** it reads "pivot on the table" from the teacher's physics description and places a stop at that edge (box tip 12/12). It reads "turned in the air" and places stops for sequential tip-overs, giving a strategy no hand-made student had: spatula with stops on both sides, box turn **12/12**, 33/36 over three seeds, vs the hand-made spatula + stop at 6/12 (20/36). It picks the grasping gripper for the bar (11/12), the only design from any proposer that keeps the grasp.
- **Wrong:** for the 180° flip it puts both stops at the same edge (two pivots in the same direction). The hand-made design stages the second stop where the box lands after the first tip, so the rule gets 0/12 vs the hand-made 12/12.

**Language models (local, free: Qwen3-4B-Thinking-2507 and Qwen2.5-7B-Instruct, 4-bit).**
- **Parsing.** Every reply parsed, one only after item-level recovery of malformed JSON.
- **Validity, Qwen2.5.** 76 of 83 designs were valid. The invalid ones put walls inside the robot base zone or wrote a list where a number belongs.
- **Validity, Qwen3-4B.** All 69 designs were valid, but 45 needed numbers repaired: anchors of [0, 0] set to the far side, out-of-range values clipped. Its thinking was cut at 2000 tokens in all 14 prompts. Three replies held only one design, and once it copied the example rationale verbatim.
- **What they choose.** Neither model chose the grasping gripper E1 among its screened designs (0 of 78; 3 of all 145 proposed designs, always in later positions), so neither solved the bar. Both like push-only and long tools with stops and rails.
- **Names vs geometry only.** Names do not help consistently:
  - Qwen2.5 with names solves 2 tasks (push + stop 11/12 on the box turn, spatula 12/12 on the box tip), without names 0;
  - Qwen3 without names solves 2 (stop + push 7/12 on the tip, spatula + stop 10/12 on the turn), with names 0.

  At this sample size (one reply per task and variant) the direction of the name effect depends on the model.

**The screen is a reliable filter.** All 18 fully planned designs whose screen found no sequence validated action by action reached 0/12. The 14 with one averaged 0.61 (8 reached ≥ 6/12). Three screened designs plus one full run cost roughly 25 min of CPU per proposer and task.

**Effector choices differ systematically:**
- the rule proposer spreads over gripper (12 of 21) and spatula;
- the LLMs spread over push-only, spatula, rod and hook;
- random draws favour long tools.

None of this changes which tasks are reachable: the boundary is set by the task and the executor, not by who proposes the design.

| proposer | designs | screened | LP-feasible | fully validated | planned in full | best held-out per task (box tip 90°, box flip 180°, box turn (in air), ball up stairs, tile slot to slot, bar upright in tube, plate flip) | tasks with ≥ 6/12 |
|---|---|---|---|---|---|---|---|
| hand | 42 | 0 | 0 | 0 | 42 | 12 · 12 · 12 · 0 · 0 · 12 · 0 | 4 |
| roles | 21 | 21 | 14 | 6 | 6 | 12 · 0 · 12 · – · 0 · 11 · 0 | 3 |
| random | 21 | 21 | 16 | 2 | 6 | 12 · 2 · 0 · 0 · 0 · – · 0 | 1 |
| llm_geom_q3 | 19 | 19 | 13 | 5 | 5 | 7 · 0 · 10 · – · 0 · – · 0 | 2 |
| llm_named_q3 | 17 | 17 | 8 | 1 | 5 | 0 · 4 · 0 · – · 0 · – · 0 | 0 |
| llm_geom_q25 | 21 | 21 | 14 | 4 | 5 | 4 · 1 · 4 · 0 · 0 · – · – | 0 |
| llm_named_q25 | 21 | 21 | 14 | 3 | 5 | 12 · 0 · 11 · 0 · 0 · – · – | 2 |

| task / proposer | hand | roles | random | llm_geom_q3 | llm_named_q3 | llm_geom_q25 | llm_named_q25 |
|---|---|---|---|---|---|---|---|
| box tip 90° | 12/12 | 12/12 | 12/12 | 7/12 | 0/12 | 4/12 | 12/12 |
| box flip 180° | 12/12 | 0/12 | 2/12 | 0/12 | 4/12 | 1/12 | 0/12 |
| box turn (in air) | 12/12 | 12/12 | 0/12 | 10/12 | 0/12 | 4/12 | 11/12 |
| ball up stairs | 0/12 | – | 0/12 | – | – | 0/12 | 0/12 |
| tile slot to slot | 0/12 | 0/12 | 0/12 | 0/12 | 0/12 | 0/12 | 0/12 |
| bar upright in tube | 12/12 | 11/12 | – | – | – | – | – |
| plate flip | 0/12 | 0/12 | 0/12 | 0/12 | 0/12 | – | – |

*Best held-out success (k/12) among each proposer's fully planned designs (hand: the best hand-made student, planner v3 where re-run). Hover a cell for the design.*

**Effector and fixture choices per proposer (all proposed designs)**

| proposer | E1 parallel gripper (grasp or push) | E2 parallel gripper, push only | E3 spatula | E4 hook | E5 rod | fixtures per design | stop / wall / rail_pair |
|---|---|---|---|---|---|---|---|
| hand | 4 | 18 | 10 | 6 | 4 | 0.55 | 14 / 7 / 2 |
| roles | 9 | 3 | 6 | 3 | 0 | 1.38 | 27 / 0 / 2 |
| random | 4 | 0 | 2 | 6 | 9 | 1.19 | 11 / 6 / 8 |
| llm_geom_q3 | 0 | 6 | 7 | 0 | 6 | 1.16 | 9 / 7 / 6 |
| llm_named_q3 | 0 | 10 | 4 | 1 | 2 | 1.35 | 14 / 4 / 5 |
| llm_geom_q25 | 0 | 5 | 6 | 6 | 4 | 1.14 | 10 / 10 / 4 |
| llm_named_q25 | 0 | 8 | 7 | 5 | 1 | 0.95 | 10 / 8 / 2 |


::: details Language-model output validity per task
| model | variant | task | parsed (outer JSON / items recovered) | valid / proposed | numbers repaired | thinking cut | gen. time (s) | tokens |
|---|---|---|---|---|---|---|---|---|
| Qwen/Qwen3-4B-Thinking-2507 | geom | box tip 90° | yes | 6/6 | 0 | yes | 665.8 | 2719 |
| Qwen/Qwen3-4B-Thinking-2507 | named | box tip 90° | yes | 6/6 | 5 | yes | 605.2 | 2569 |
| Qwen/Qwen3-4B-Thinking-2507 | geom | box flip 180° | yes | 6/6 | 3 | yes | 626.0 | 2527 |
| Qwen/Qwen3-4B-Thinking-2507 | named | box flip 180° | yes | 1/1 | 0 | yes | 599.9 | 2139 |
| Qwen/Qwen3-4B-Thinking-2507 | geom | box turn (in air) | yes | 6/6 | 6 | yes | 846.1 | 2661 |
| Qwen/Qwen3-4B-Thinking-2507 | named | box turn (in air) | items recovered | 6/6 | 6 | yes | 505.6 | 2532 |
| Qwen/Qwen3-4B-Thinking-2507 | geom | ball up stairs | yes | 6/6 | 6 | yes | 622.1 | 2703 |
| Qwen/Qwen3-4B-Thinking-2507 | named | ball up stairs | yes | 6/6 | 5 | yes | 683.2 | 2992 |
| Qwen/Qwen3-4B-Thinking-2507 | geom | tile slot to slot | yes | 1/1 | 0 | yes | 706.7 | 2759 |
| Qwen/Qwen3-4B-Thinking-2507 | named | tile slot to slot | yes | 6/6 | 4 | yes | 826.0 | 2556 |
| Qwen/Qwen3-4B-Thinking-2507 | geom | bar upright in tube | yes | 6/6 | 2 | yes | 642.0 | 2698 |
| Qwen/Qwen3-4B-Thinking-2507 | named | bar upright in tube | yes | 1/1 | 0 | yes | 515.2 | 2151 |
| Qwen/Qwen3-4B-Thinking-2507 | geom | plate flip | yes | 6/6 | 4 | yes | 550.9 | 2692 |
| Qwen/Qwen3-4B-Thinking-2507 | named | plate flip | yes | 6/6 | 4 | yes | 498.3 | 2632 |
| Qwen/Qwen2.5-7B-Instruct | geom | box tip 90° | yes | 6/6 | 0 | no | 17.2 | 385 |
| Qwen/Qwen2.5-7B-Instruct | named | box tip 90° | yes | 6/6 | 0 | no | 20.0 | 449 |
| Qwen/Qwen2.5-7B-Instruct | geom | box flip 180° | yes | 6/6 | 1 | no | 27.3 | 562 |
| Qwen/Qwen2.5-7B-Instruct | named | box flip 180° | yes | 6/6 | 0 | no | 29.4 | 386 |
| Qwen/Qwen2.5-7B-Instruct | geom | box turn (in air) | yes | 6/6 | 0 | no | 35.7 | 486 |
| Qwen/Qwen2.5-7B-Instruct | named | box turn (in air) | yes | 6/6 | 0 | no | 46.6 | 496 |
| Qwen/Qwen2.5-7B-Instruct | geom | ball up stairs | yes | 4/6 | 0 | no | 64.3 | 515 |
| Qwen/Qwen2.5-7B-Instruct | named | ball up stairs | yes | 3/6 | 0 | no | 41.9 | 523 |
| Qwen/Qwen2.5-7B-Instruct | geom | tile slot to slot | yes | 5/5 | 0 | no | 74.7 | 678 |
| Qwen/Qwen2.5-7B-Instruct | named | tile slot to slot | yes | 5/6 | 0 | no | 55.4 | 491 |
| Qwen/Qwen2.5-7B-Instruct | geom | bar upright in tube | yes | 5/6 | 0 | no | 41.0 | 380 |
| Qwen/Qwen2.5-7B-Instruct | named | bar upright in tube | yes | 6/6 | 0 | no | 57.9 | 503 |
| Qwen/Qwen2.5-7B-Instruct | geom | plate flip | yes | 6/6 | 0 | no | 64.8 | 550 |
| Qwen/Qwen2.5-7B-Instruct | named | plate flip | yes | 6/6 | 0 | no | 67.0 | 564 |

:::

::: details Every fully planned design, with the proposer's rationale
| task | design | proposer | effector | fixtures | screen score | held-out | rationale (proposer's) |
|---|---|---|---|---|---|---|---|
| box tip 90° | llm_named_q25_1 | llm_named_q25 | E3 (spatula) | none | 2.90 | 12/12 | The spatula can slide under the box to provide guidance and pivot it. |
| box tip 90° | random_2 | random | E3 (spatula) | none | 2.90 | 12/12 | uniform random draw |
| box tip 90° | roles_0 | roles | E1 (parallel gripper (grasp or push)) | stop h 13 mm, gap 2 mm, side far | 2.95 | 12/12 | pivot on table: a stop holds the pivot edge; effector E1 (role score 24.6) |
| box tip 90° | llm_geom_q3_0 | llm_geom_q3 | E2 (parallel gripper, push only) | stop h 12 mm, gap 2 mm, side far | 2.95 | 7/12 | E2 pushes the box's far edge to rotate around the stop fixture pivot (contact role: pivot) as in human demo |
| box tip 90° | llm_geom_q25_0 | llm_geom_q25 | E2 (parallel gripper, push only) | stop h 12 mm, gap 2 mm, side far | 2.95 | 4/12 | The end-effector pushes the box, the stop fixture provides a pivot point for tipping the box. |
| box tip 90° | llm_geom_q25y_0 | llm_geom_q25y | E2 (parallel gripper, push only) | stop h 12 mm, gap 2 mm, side far | 2.95 | 4/12 | E2 drives the pivot while the stop acts as the support. |
| box tip 90° | llm_geom_q3y_0 | llm_geom_q3y | E2 (parallel gripper, push only) | stop h 12 mm, gap 2 mm, side far | 2.95 | 4/12 | E2 acts as pivot (driving rotation) while the stop fixture provides a fixed pivot point on the table to minimize lateral drift during rotation |
| box tip 90° | llm_named_q25y_0 | llm_named_q25y | E2 (parallel gripper, push only) | stop h 12 mm, gap 2 mm, side far | 2.95 | 4/12 | E2 pushes the box 90 degrees using the table as a pivot, while the stop prevents lateral movement. |
| box tip 90° | llm_named_q3_0 | llm_named_q3 | E2 (parallel gripper, push only) | none | 0.40 | 0/12 | Use E2's push face to pivot the box around its natural contact point on the table (no fixtures needed as human demo shows table acts as pivot support) |
| box tip 90° | llm_named_q3y_2 | llm_named_q3y | Y3 (spoon (YCB 031)) | rail_pair h 25 mm, gap 8 mm, side far | 0.52 | 0/12 | Y3 acts as drive during pivot while rail_pair provides lateral guidance to maintain center of mass |
| box tip 90° | randomy_0 | randomy | Y8 (skillet (YCB 027)) | stop h 8 mm, gap 70 mm, side right | 2.90 | 0/12 | uniform random draw |
| box flip 180° | llm_geom_q25y_1 | llm_geom_q25y | E3 (spatula) | wall h 40 mm, gap 20 mm, side near | 2.90 | 6/12 |  |
| box flip 180° | llm_named_q3_0 | llm_named_q3 | E2 (parallel gripper, push only) | stop h 12 mm, gap 2 mm, side far; stop h 12 mm, gap 2 mm, side near | 2.90 | 4/12 | E2 provides push force to drive rotation while fixtures act as pivot points for stable inversion |
| box flip 180° | random_1 | random | E5 (rod) | none | 2.90 | 2/12 | uniform random draw |
| box flip 180° | llm_geom_q25_1 | llm_geom_q25 | E3 (spatula) | wall h 40 mm, gap 60 mm, side far | 2.90 | 1/12 | The E3 end-effector slides under the box, lifting it while the wall provides lateral guidance and support for pivoting. |
| box flip 180° | llm_geom_q3y_0 | llm_geom_q3y | E2 (parallel gripper, push only) | stop h 12 mm, gap 2 mm, side far; stop h 12 mm, gap 2 mm, side near | 2.90 | 1/12 | E2 provides pivot drive force to rotate the box around the stop fixtures acting as pivot points during the initial tilt phase, with fixtures preventing lateral  |
| box flip 180° | llm_geom_q3_0 | llm_geom_q3 | E2 (parallel gripper, push only) | stop h 12 mm, gap 2 mm, side far; stop h 12 mm, gap 2 mm, side near | 2.90 | 0/12 | E2 provides pushing force while fixtures act as pivot points to minimize sliding and ensure controlled rotation |
| box flip 180° | llm_named_q25_2 | llm_named_q25 | E4 (hook) | stop h 12 mm, gap 2 mm, side far | 0.52 | 0/12 |  |
| box flip 180° | llm_named_q25y_2 | llm_named_q25y | Y1 (spatula (YCB 033)) | wall h 40 mm, gap 2 mm, side far | 0.52 | 0/12 | Y1 uses the wall to guide the box during flipping, while the wall stops the box from sliding off. |
| box flip 180° | llm_named_q3y_1 | llm_named_q3y | Y3 (spoon (YCB 031)) | wall h 150 mm, gap 10 mm, side far | 0.52 | 0/12 |  |
| box flip 180° | randomy_1 | randomy | Y9 (plate (YCB 029)) | none | 0.52 | 0/12 | uniform random draw |
| box flip 180° | roles_0 | roles | E1 (parallel gripper (grasp or push)) | stop h 13 mm, gap 2 mm, side far; stop h 13 mm, gap 2 mm, side far | 0.40 | 0/12 | pivot on table: a stop holds the pivot edge; pivot on table: a stop holds the pivot edge; effector E1 (role score 24.4) |
| box turn (in air) | roles_0 | roles | E3 (spatula) | stop h 8 mm, gap 2 mm, side far; stop h 8 mm, gap 2 mm, side near | 2.95 | 12/12 | turn in the air: tip it over a stop instead; turn in the air: tip it over a stop instead (other side); effector E3 (role score 5.9) |
| box turn (in air) | llm_named_q25_0 | llm_named_q25 | E2 (parallel gripper, push only) | stop h 12 mm, gap 2 mm, side far | 2.95 | 11/12 | The parallel gripper pushes the box while the stop fixture provides a pivot point. |
| box turn (in air) | llm_geom_q3_0 | llm_geom_q3 | E3 (spatula) | stop h 12 mm, gap 2 mm, side far | 2.95 | 10/12 | E3 acts as a pivot point for rotation while the fixture provides a stable pivot axis against the table during lift |
| box turn (in air) | llm_geom_q25_0 | llm_geom_q25 | E2 (parallel gripper, push only) | stop h 12 mm, gap 2 mm, side far | 2.95 | 4/12 | The end-effector pushes the box, while the stop fixture allows pivoting. |
| box turn (in air) | llm_geom_q25y_2 | llm_geom_q25y | E2 (parallel gripper, push only) | stop h 12 mm, gap 2 mm, side far | 2.95 | 4/12 | E2 pushes the box, stop prevents it from sliding sideways |
| box turn (in air) | llm_geom_q3y_0 | llm_geom_q3y | E2 (parallel gripper, push only) | stop h 12 mm, gap 2 mm, side far | 2.95 | 4/12 | E2 acts as pivot to rotate box in air while fixture provides stable pivot point against table to prevent contact during rotation |
| box turn (in air) | llm_named_q25y_0 | llm_named_q25y | E2 (parallel gripper, push only) | stop h 12 mm, gap 2 mm, side far | 2.95 | 4/12 | The parallel gripper pushes the box while the stop provides a pivot point for the box to turn. |
| box turn (in air) | llm_named_q3y_0 | llm_named_q3y | E2 (parallel gripper, push only) | stop h 12 mm, gap 2 mm, side far | 2.95 | 4/12 | E2 provides pivot point contact for rotation while fixtures stabilize the base during air rotation |
| box turn (in air) | llm_named_q3_1 | llm_named_q3 | E2 (parallel gripper, push only) | rail_pair h 25 mm, gap 2 mm, side far | 0.40 | 0/12 | rail_pair guides rotation while minimizing contact with table during air rotation phase |
| box turn (in air) | random_0 | random | E1 (parallel gripper (grasp or push)) | stop h 33 mm, gap 66 mm, side near; rail_pair h 93 mm, gap 2 mm, side near | 0.40 | 0/12 | uniform random draw |
| box turn (in air) | randomy_0 | randomy | E2 (parallel gripper, push only) | stop h 33 mm, gap 66 mm, side near; rail_pair h 93 mm, gap 2 mm, side near | 0.40 | 0/12 | uniform random draw |
| ball up stairs | llm_geom_q25_1 | llm_geom_q25 | E5 (rod) | rail_pair h 60 mm, gap 30 mm, side far | 0.40 | 0/12 | The end-effector pushes the ball along the rails to lift it, with the rail_pair providing guidance. |
| ball up stairs | llm_geom_q25y_2 | llm_geom_q25y | E3 (spatula) | rail_pair h 40 mm, gap 30 mm, side far | 0.40 | 0/12 | The flat plate on E3 can guide the ball up the steps using the rails for lateral control. |
| ball up stairs | llm_named_q25_2 | llm_named_q25 | E3 (spatula) | rail_pair h 20 mm, gap 30 mm, side far | 0.40 | 0/12 | The spatula slides under the ball and uses the rails to guide the lifting motion. |
| ball up stairs | llm_named_q25y_2 | llm_named_q25y | Y1 (spatula (YCB 033)) | wall h 40 mm, gap 50 mm, side far | 0.40 | 0/12 | The spatula-shaped YCB tool slides the ball up the steps while the wall provides lateral guidance and prevents the ball from moving sideways. |
| ball up stairs | llm_named_q3y_1 | llm_named_q3y | Y8 (skillet (YCB 027)) | wall h 80 mm, gap 20 mm, side far | 0.40 | 0/12 | Y8's wide flat end acts as a guide to maintain contact with the ball while the wall fixture provides pivot support during step transitions |
| ball up stairs | random_1 | random | E4 (hook) | wall h 88 mm, gap 7 mm, side right; stop h 19 mm, gap 58 mm, side left | 0.40 | 0/12 | uniform random draw |
| ball up stairs | randomy_1 | randomy | Y6 (hammer (YCB 048)) | wall h 88 mm, gap 7 mm, side right; stop h 19 mm, gap 58 mm, side left | 0.40 | 0/12 | uniform random draw |
| tile slot to slot | llm_geom_q25_0 | llm_geom_q25 | E4 (hook) | wall h 40 mm, gap 2 mm, side near; stop h 12 mm, gap 2 mm, side far | 0.55 | 0/12 | E4 pulls the tile from the slot, wall guides it, and stop prevents it from overshooting |
| tile slot to slot | llm_geom_q25y_0 | llm_geom_q25y | E4 (hook) | wall h 40 mm, gap 2 mm, side near; stop h 12 mm, gap 2 mm, side far | 0.55 | 0/12 |  |
| tile slot to slot | llm_geom_q3_0 | llm_geom_q3 | E2 (parallel gripper, push only) | stop h 12 mm, gap 2 mm, side far | 0.05 | 0/12 | one sentence: which contact role each element takes over |
| tile slot to slot | llm_geom_q3y_2 | llm_geom_q3y | E1 (parallel gripper (grasp or push)) | stop h 18 mm, gap 4 mm, side far | 0.05 | 0/12 | E1 handles initial grasp and pivot, fixture provides pivot point for 180° rotation during turning phase |
| tile slot to slot | llm_named_q25_1 | llm_named_q25 | E3 (spatula) | wall h 40 mm, gap 60 mm, side far | 0.55 | 0/12 | The spatula slides under the tile and uses the wall to guide it into the new slot. |
| tile slot to slot | llm_named_q25y_1 | llm_named_q25y | E3 (spatula) | wall h 40 mm, gap 60 mm, side far | 0.55 | 0/12 | The spatula slides under the tile, the wall guides the movement. |
| tile slot to slot | llm_named_q3_2 | llm_named_q3 | E4 (hook) | wall h 80 mm, gap 20 mm, side far | 0.55 | 0/12 | E4 pulls tile from slot; wall acts as pivot point for 14° rotation |
| tile slot to slot | random_0 | random | E5 (rod) | stop h 10 mm, gap 19 mm, side left | 0.55 | 0/12 | uniform random draw |
| tile slot to slot | randomy_2 | randomy | Y7 (adjustable wrench (YCB 042)) | stop h 14 mm, gap 67 mm, side left | 0.55 | 0/12 | uniform random draw |
| tile slot to slot | roles_2 | roles | E3 (spatula) | stop h 8 mm, gap 2 mm, side left | 0.55 | 0/12 | turn in the air: tip it over a stop instead; effector E3 (role score 16.2) |
| bar upright in tube | roles_2 | roles | E1 (parallel gripper (grasp or push)) | stop h 6 mm, gap 2 mm, side near | 2.95 | 11/12 | pivot on table: a stop holds the pivot edge; effector E1 (role score 0.4) |
| plate flip | llm_geom_q25y_1 | llm_geom_q25y | E3 (spatula) | wall h 60 mm, gap 60 mm, side near | 0.40 | 0/12 | E3 slides the plate along the wall until it is upside down, with the wall providing lateral guidance and support. |
| plate flip | llm_geom_q3_1 | llm_geom_q3 | E3 (spatula) | rail_pair h 25 mm, gap 3 mm, side far | 0.40 | 0/12 | E3 slides under the plate to guide rotation; rail_pair provides lateral guidance to stabilize the pivot motion |
| plate flip | llm_named_q3_1 | llm_named_q3 | E3 (spatula) | wall h 50 mm, gap 15 mm, side far | 0.40 | 0/12 | E3 slides under the plate to guide rotation; the wall fixture provides a pivot axis for controlled flipping |
| plate flip | random_2 | random | E4 (hook) | rail_pair h 103 mm, gap 52 mm, side right; stop h 33 mm, gap 90 mm, side right | 0.52 | 0/12 | uniform random draw |
| plate flip | randomy_2 | randomy | Y6 (hammer (YCB 048)) | rail_pair h 103 mm, gap 52 mm, side right; stop h 33 mm, gap 90 mm, side right | 0.52 | 0/12 | uniform random draw |
| plate flip | roles_0 | roles | E4 (hook) | stop h 6 mm, gap 2 mm, side near | 0.40 | 0/12 | pivot on fixture:platform: a stop holds the pivot edge; effector E4 (role score 134.8) |

:::

::: details Does the cheap screen predict the full run?
| screen outcome | designs planned in full | mean held-out success | with ≥ 6/12 |
|---|---|---|---|
| feasible, no fully validated sequence | 33 | 0.00 | 0 |
| a fully validated sequence | 24 | 0.48 | 9 |

:::

### Extended tool library: YCB scans as candidate tools

**Conclusion: offering the proposers nine scanned YCB tools did not produce a single better student. The language models mostly kept choosing the built-in tools, and the YCB designs they or the random draws proposed almost never passed physics validation.**

**What changed.** The design library grew from 5 to 14 tools:
- the five built-in effectors;
- nine scanned YCB objects mounted rigidly on the wrist: spatula, fork, spoon, knife, flat screwdriver, hammer, adjustable wrench, skillet, plate.

How the six new scans (fork, spoon, knife, screwdriver, hammer, wrench) were set up:
- **Collision geometry:** convex hulls of ~1.3 cm slices along their principal axis (`scripts/gct/build_ycb_tools.py generic`).
- **Mount**, derived from the geometry alone (`bdex.gct.effectors._auto_mount`): the handle is the thinner end, gripped 3 cm inside it; the functional end points away from the wrist; the thinnest direction of the functional end faces up.
- **Description given to the LLMs:** measured from each mesh (reach, width, thickness, the far end's size, mass), plus the YCB name in the named variant.

**Proposers and budget:**
- Qwen2.5-7B, geometry only / named;
- Qwen3-4B-Thinking, thinking cut at 1000 tokens. Only 9 of 14 replies exist: the run crashed with a CUDA "unspecified launch failure", and after the PC's suspend the GPU was unavailable;
- uniform random draws over all 14 tools.

As before: 3 screened designs per task, and the best-screened one planned in full.

**How often a YCB tool was chosen** (screened designs):
- Qwen2.5: 8 of 42 (the YCB spatula 5, plate 2, skillet 1);
- Qwen3-4B: 9 of 27 (spoon 3, hammer 2, skillet 2, knife 1, screwdriver 1);
- random: 17 of 21.

With names shown, Qwen2.5 picked the YCB spatula more often; Qwen3 picked the spoon. Both still preferred the built-in push-only gripper and spatula.

**What physics said:**
- YCB designs were LP-feasible on several tasks: the YCB spatula on the box flip and the ball; skillet, hammer and fork on the box tip; the hammer on the box turn; the wrench on the tile.
- Only **one** passed transition validation (skillet + stop on the box tip, a random draw), and its full run got **0/12**.
- Every full-run success on the extended library used a built-in tool: spatula + wall on the box flip 6/12 (Qwen2.5 geometry only), and push + stop on the box tip and turn 4/12. The push + stop runs reached the goal in 12/12 starts but lost 8 on force above 80 N. Their stop sits 2 mm away; the hand-made design's sits 1 mm away and gets 36/36 over 3 seeds.
- At an equal budget the larger library did *worse* than the base one: Qwen2.5 solved 0–1 tasks instead of 0–2, and random 0 instead of 1.

**Why, as far as the data shows (author inference):**
- The scanned tools are short (17–19 cm for the cutlery) and have rounded, thick working ends: 0.9–1.9 cm, against the procedural spatula's 8 mm plate offset 2.5 cm below its shaft.
- The YCB spatula and plate have thin ends, but their blades are tilted and curved relative to the mount, so the edge does not lie flat on the table to slide under an object.
- More choice mainly added designs that the screen rejects.

A real tool search would need either mounts optimised per tool (an angle, a grasp point), or designs that also choose how the tool is held.

| proposer | designs | screened | LP-feasible | fully validated | planned in full | best held-out per task (box tip 90°, box flip 180°, box turn (in air), ball up stairs, tile slot to slot, bar upright in tube, plate flip) | tasks with ≥ 6/12 |
|---|---|---|---|---|---|---|---|
| random | 21 | 21 | 16 | 2 | 6 | 12 · 2 · 0 · 0 · 0 · – · 0 | 1 |
| llm_named_q25 | 21 | 21 | 14 | 3 | 5 | 12 · 0 · 11 · 0 · 0 · – · – | 2 |
| randomy | 21 | 21 | 13 | 1 | 6 | 0 · 0 · 0 · 0 · 0 · – · 0 | 0 |
| llm_geom_q25y | 21 | 21 | 15 | 4 | 6 | 4 · 6 · 4 · 0 · 0 · – · 0 | 1 |
| llm_named_q25y | 21 | 21 | 13 | 4 | 5 | 4 · 0 · 4 · 0 · 0 · – · – | 0 |
| llm_geom_q3y | 15 | 15 | 11 | 3 | 4 | 4 · 1 · 4 · – · 0 · – · – | 0 |
| llm_named_q3y | 12 | 12 | 9 | 3 | 4 | 0 · 0 · 4 · 0 · – · – · – | 0 |

| task / proposer | random | llm_named_q25 | randomy | llm_geom_q25y | llm_named_q25y | llm_geom_q3y | llm_named_q3y |
|---|---|---|---|---|---|---|---|
| box tip 90° | 12/12 | 12/12 | 0/12 | 4/12 | 4/12 | 4/12 | 0/12 |
| box flip 180° | 2/12 | 0/12 | 0/12 | 6/12 | 0/12 | 1/12 | 0/12 |
| box turn (in air) | 0/12 | 11/12 | 0/12 | 4/12 | 4/12 | 4/12 | 4/12 |
| ball up stairs | 0/12 | 0/12 | 0/12 | 0/12 | 0/12 | – | 0/12 |
| tile slot to slot | 0/12 | 0/12 | 0/12 | 0/12 | 0/12 | 0/12 | – |
| bar upright in tube | – | – | – | – | – | – | – |
| plate flip | 0/12 | – | 0/12 | 0/12 | – | – | – |

*Best held-out success (k/12) among each proposer's fully planned designs (hand: the best hand-made student, planner v3 where re-run). Hover a cell for the design.*

**Effector and fixture choices per proposer (extended library; the base-library proposers for reference)**

| proposer | E1 parallel gripper (grasp or push) | E2 parallel gripper, push only | E3 spatula | E4 hook | E5 rod | Y1 spatula (YCB 033) | Y2 fork (YCB 030) | Y3 spoon (YCB 031) | Y4 knife (YCB 032) | Y5 flat screwdriver (YCB 044) | Y6 hammer (YCB 048) | Y7 adjustable wrench (YCB 042) | Y8 skillet (YCB 027) | Y9 plate (YCB 029) | fixtures per design | stop / wall / rail_pair |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| random | 4 | 0 | 2 | 6 | 9 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1.19 | 11 / 6 / 8 |
| llm_named_q25 | 0 | 8 | 7 | 5 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0.95 | 10 / 8 / 2 |
| randomy | 2 | 2 | 0 | 0 | 0 | 1 | 1 | 0 | 1 | 1 | 4 | 2 | 3 | 4 | 1.19 | 11 / 6 / 8 |
| llm_geom_q25y | 0 | 5 | 7 | 2 | 3 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 1 | 1.14 | 12 / 9 / 3 |
| llm_named_q25y | 1 | 6 | 7 | 0 | 3 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 1.14 | 12 / 11 / 1 |
| llm_geom_q3y | 1 | 5 | 4 | 0 | 0 | 0 | 0 | 0 | 1 | 1 | 2 | 0 | 1 | 0 | 1.27 | 10 / 4 / 5 |
| llm_named_q3y | 1 | 5 | 1 | 0 | 1 | 0 | 0 | 3 | 0 | 0 | 0 | 0 | 1 | 0 | 1.08 | 7 / 4 / 2 |


### Planner v3 and the hand-made students

**Conclusion: the first automatic designs exposed a planner artefact, and fixing it was a prerequisite for comparing designs fairly.**

A rule design (closed-gripper push plus a stop beyond the box's far edge) differed from the hand-made `push_stop` by 1 mm of gap and 0.75 mm of height. It screened as infeasible, while the hand-made stop solves box tip 12/12.

A controlled re-screen located the cause, with the same allocation code and starts (`docs/oct29/caveats.md`, diagnostic):
- **Not the name:** renaming the hand stop changed nothing.
- **Not the height:** the design stop at 12 mm was still infeasible.
- **The gap:** with a 2 mm gap, the "tip over the stop" action had no LP-feasible contact; with 1 mm it had 4.

v2 rotated the object about a stop edge it did not touch yet, and the LP rejected the missing pivot contact. The same cliff made "slide toward the stop (ending 3 mm short), then tip over it" impossible, even for hand-made stops.

Planner v3 slides the object into contact before the pivot. After the fix, the 2 mm and 22 mm stops both screen as feasible ("tip over d0_stop (slid 2 mm)" / "(slid 22 mm)").

Hand-made students whose plans can involve a fixture edge were re-planned with v3 (tag `_v3`): box tip 6, box flip 3, tile 7, plate 5. **All 21 re-planned cells reproduce their oct28 result exactly (the same k/12)**, so the fix changes no hand-made result; it only opens placements other than 1 mm to the automatic designs. Students with no fixture at all, the ball (a sphere uses the climb primitive, not fixture pivots) and the bar and box turn students (cut to fit the budget) keep their oct28 runs.

::: details Hand-made students: oct28 planner (v2) vs oct29 planner (v3)
| task | hand-made student | oct28 planner (v2) | oct29 planner (v3) |
|---|---|---|---|
| box tip 90° | closed-jaw pushes, open table | 0/12 | 0/12 |
| box tip 90° | closed-jaw pushes, 12 mm stop beyond the far side | 12/12 | 12/12 |
| box tip 90° | closed-jaw pushes, wall beyond the far side | 0/12 | 0/12 |
| box tip 90° | closed-jaw pushes, corner (far + side wall) | 0/12 | 0/12 |
| box tip 90° | mounted spatula, open table | 12/12 | 12/12 |
| box tip 90° | mounted spatula, 12 mm stop | 8/12 | 8/12 |
| box tip 90° | mounted hook, open table | 12/12 | – |
| box tip 90° | mounted rod, 12 mm stop | 0/12 | – |
| box flip 180° | closed-jaw pushes, open table | 0/12 | – |
| box flip 180° | closed-jaw pushes, 12 mm stop beyond the far side | 5/12 | 5/12 |
| box flip 180° | closed-jaw pushes, two 12 mm stops (staged) | 12/12 | 12/12 |
| box flip 180° | closed-jaw pushes, corner (far + side wall) | 0/12 | – |
| box flip 180° | mounted spatula, open table | 12/12 | – |
| box flip 180° | mounted spatula, 12 mm stop | 10/12 | 10/12 |
| box flip 180° | mounted hook, open table | 10/12 | – |
| box flip 180° | mounted rod, 12 mm stop | 5/12 | – |
| box turn (in air) | closed-jaw pushes, open table | 0/12 | – |
| box turn (in air) | closed-jaw pushes, 12 mm stop beyond the far side | 12/12 | – |
| box turn (in air) | closed-jaw pushes, corner (far + side wall) | 0/12 | – |
| box turn (in air) | mounted spatula, 12 mm stop | 6/12 | – |
| ball up stairs | closed-jaw pushes, open table | 0/12 | – |
| ball up stairs | closed-jaw pushes, side rails | 0/12 | – |
| ball up stairs | mounted spatula, open table | 0/12 | – |
| ball up stairs | mounted hook, open table | 0/12 | – |
| ball up stairs | mounted rod, side rails | 0/12 | – |
| ball up stairs | jaw (push + grasp), open table | 0/12 | – |
| tile slot to slot | jaw (push + grasp), open table | 0/12 | 0/12 |
| tile slot to slot | closed-jaw pushes, open table | – | 0/12 |
| tile slot to slot | closed-jaw pushes, 12 mm stop beyond the far side | 0/12 | 0/12 |
| tile slot to slot | mounted spatula, open table | 0/12 | 0/12 |
| tile slot to slot | mounted spatula, 12 mm stop | 0/12 | 0/12 |
| tile slot to slot | mounted hook, open table | 0/12 | 0/12 |
| tile slot to slot | mounted rod, 12 mm stop | 0/12 | 0/12 |
| bar upright in tube | jaw (push + grasp), open table | 12/12 | – |
| bar upright in tube | closed-jaw pushes, open table | no plan | – |
| bar upright in tube | mounted spatula, open table | no plan | – |
| bar upright in tube | mounted hook, open table | no plan | – |
| plate flip | jaw (push + grasp), open table | 0/12 | 0/12 |
| plate flip | closed-jaw pushes, open table | 0/12 | 0/12 |
| plate flip | closed-jaw pushes, 12 mm stop beyond the far side | no plan | no plan |
| plate flip | mounted spatula, open table | no plan | no plan |
| plate flip | mounted hook, open table | no plan | no plan |

:::

### Videos

Left: the MANO teacher (time-scaled; for a boundary variant, which has no teacher, the scene). Right: the student, re-simulated in CPU PhysX with measured contact forces (blue: robot or tool on the object, green: table and fixtures) and its contact-role timeline. Failure clips are labelled FAILED.

**Strategies per resource level**

> Video `results/crt/media/oct29/bar_insert__jaw_table__goal_s0__k0.mp4`: bar upright in tube, resource level R0: jaw (push + grasp), open table — held-out 12/12, shown: a successful held-out start (0)
> Video `results/crt/media/oct29/bar_insert__d_roles_2__goal_s0__k0.mp4`: bar upright in tube, resource level R1: design roles_2 (parallel gripper (grasp or push), stop) — held-out 11/12, shown: a successful held-out start (0)
> Video `results/crt/media/oct29/box_flip__push_stops__goal_s0__k0.mp4`: box flip 180°, resource level R1: closed-jaw pushes, two 12 mm stops (staged) — held-out 12/12, shown: a successful held-out start (0)
> Video `results/crt/media/oct29/box_flip__spatula_table__goal_s0__k0.mp4`: box flip 180°, resource level R2: mounted spatula, open table — held-out 12/12, shown: a successful held-out start (0)
> Video `results/crt/media/oct29/box_flip__spatula_stop__goal_s0__k0.mp4`: box flip 180°, resource level R3: mounted spatula, 12 mm stop — held-out 10/12, shown: a successful held-out start (0)
> Video `results/crt/media/oct29/box_tip__d_llm_named_q25_1__goal_s0__k0.mp4`: box tip 90°, resource level R2: design llm_named_q25_1 (spatula, no fixture) — held-out 12/12, shown: a successful held-out start (0)
> Video `results/crt/media/oct29/box_tip__spatula_stop__goal_s0__k0.mp4`: box tip 90°, resource level R3: mounted spatula, 12 mm stop — held-out 8/12, shown: a successful held-out start (0)
> Video `results/crt/media/oct29/box_turn_air__push_stop__goal_s0__k0.mp4`: box turn (in air), resource level R1: closed-jaw pushes, 12 mm stop beyond the far side — held-out 12/12, shown: a successful held-out start (0)
> Video `results/crt/media/oct29/box_turn_air__d_roles_0__goal_s0__k0.mp4`: box turn (in air), resource level R3: design roles_0 (spatula, stop, stop) — held-out 12/12, shown: a successful held-out start (0)
> Video `results/crt/media/oct29/tile_slot__toolbox_spatula_hook_jaw__goal_s0__k0.mp4`: tile slot to slot, resource level R4: toolbox: bare jaw + spatula + hook, tool changes, open table — held-out 10/12, shown: a successful held-out start (0)
**New strategies found by the design proposers**

> Video `results/crt/media/oct29/box_tip__d_roles_0__goal_s0__k0.mp4`: box tip 90°, design roles_0 by the roles proposer (new strategy): parallel gripper (grasp or push) + stop — held-out 12/12, shown: a successful start (0). Proposer's rationale: pivot on table: a stop holds the pivot edge; effector E1 (role score 24.6)
**Boundary sweeps: last success and first failure**

> Video `results/crt/media/oct29/box_tip__s080_m05__jaw_table__goal_s0__k0.mp4`: box_tip, box x0.80, object friction 0.5 with jaw (push + grasp), open table — held-out 12/12 (goal reached with any force 12): a box that fits the 8.9 cm jaw is grasped and turned; shown: a successful held-out start (0)
> Video `results/crt/media/oct29/box_tip__s100_m05__jaw_table__goal_s0__k0.mp4`: box_tip, box x1.00, object friction 0.5 with jaw (push + grasp), open table — held-out 0/12 (goal reached with any force 6): the benchmark box is too wide to grasp: the gripper alone fails; shown: a FAILED held-out start (0)
> Video `results/crt/media/oct29/box_tip__s100_m01__push_stop__goal_s0__k0.mp4`: box_tip, box x1.00, object friction 0.1 with closed-jaw pushes, 12 mm stop beyond the far side — held-out 9/12 (goal reached with any force 12): low friction (pair 0.30): tipping over the stop (pooled over 3 seeds 20/36); shown: a successful held-out start (0)
> Video `results/crt/media/oct29/box_tip__s100_m01__spatula_table__goal_s0__k0.mp4`: box_tip, box x1.00, object friction 0.1 with mounted spatula, open table — held-out 0/12 (goal reached with any force 0): low friction (pair 0.30), seed 0: the spatula fails in every start, yet seeds 1-2 reach 12/12 each, so this is a run-level failure, not a friction boundary; shown: a FAILED held-out start (0)
> Video `results/crt/media/oct29/ball_stairs__h20__push_table__goal_s0__k0.mp4`: ball_stairs, 2.0 cm steps with closed-jaw pushes, open table — held-out 0/12 (goal reached with any force 0): even 2 cm steps: the push jams the rolling ball; shown: a FAILED held-out start (0)
> Video `results/crt/media/oct29/ball_stairs__h20__rod_rails__goal_s0__k9.mp4`: ball_stairs, 2.0 cm steps with mounted rod, side rails — held-out 1/12 (goal reached with any force 3): 2 cm steps: rod + rails, the one ball success in the sweep; shown: a successful held-out start (9)
**H4: the same plan without object feedback**

> Video `results/crt/media/oct29/box_tip__push_stop__goal_s0__k0__bias_1cm.mp4`: box tip 90° — closed-jaw pushes, 12 mm stop beyond the far side, the same plan with the seen object position 1 cm off (12/12 vs nominal 12/12); shown: held-out start 0, success
> Video `results/crt/media/oct29/bar_insert__jaw_table__goal_s0__k0__bias_1cm.mp4`: bar upright in tube — jaw (push + grasp), open table, the same plan with the seen object position 1 cm off (0/12 vs nominal 12/12); shown: held-out start 0, FAILED
> Video `results/crt/media/oct29/box_tip__spatula_table__goal_s0__k0__obs_5mm.mp4`: box tip 90° — mounted spatula, open table, the same plan with pose noise 5 mm / 3° per control step (1/12 vs nominal 12/12); shown: held-out start 0, FAILED
## Related work


*2026-10-29. Branch `contact-redistribution`, contact-role transfer (CRT) stage with student design and boundary sweeps.
Every paper below was checked by exact title in search results and on its arXiv abstract page, DOI or publisher /
proceedings page on 2026-10-28. Descriptions come from abstracts and proceedings pages, not full-text reads. The
"overlap" and "limitation" columns are author inference. Project numbers are measured simulation results from
`docs/oct28/CRT_method_and_results.md` (seed 0, single runs per cell); the design and boundary-sweep results of this week
are not reported here.*

Terms: **intrinsic dexterity** is dexterity from the hand's own actuated fingers; **extrinsic dexterity** is dexterity
from resources outside the hand: gravity, environment contacts, arm motion and tools (Chavan-Dafle et al. 2014). A
**contact role** is what a contact does for the object: support, pivot, drive, guide or hold in the air. A **contact
mode** is the sticking / sliding / separating state of every contact.

### Conclusion

The closest prior work is Hou, Jia & Mason (2020, shared grasping), which already states H1 in planar, quasi-static
form (environment contacts take over hand contacts and the most robust contact mode is chosen), and HiDex (Cheng et al.
2024), which plans environment contact modes and robot contacts jointly across seven hand configurations. Wu et al.
(2024) and Li & Brock (2026) transfer one demonstration as a sequence of extrinsic contacts or environmental-constraint
primitives but keep the demonstrator's embodiment, while contact-based retargeting (Lakshmipathy et al. 2022; Yang et
al. 2026; Huang et al. 2026) moves human contacts to other robot hands or arm links, never to fixtures or tools. For the
new design step, VLMgineer (Gao et al. 2026) already has a vision-language model propose tool geometry and actions that
simulation refines and checks, so a physics-verified LLM proposer is not new on its own. The novelty threat is
therefore high for every component; what survives is narrower: a multi-finger teacher's contact roles reassigned to a
gripper, tools and *designed* passive fixtures, with measured boundaries of where the substitution holds and which task
classes stay out of reach. That claim is only as strong as the boundary maps, and the teacher-information comparison so
far shows the teacher helping only as a ranking prior under a tight search budget (one seed).

### Comparison matrix

Clusters: **A** extrinsic dexterity and shared grasping · **B** contact-mode planning · **C** retargeting human
demonstrations / cross-embodiment · **D** tool and environment co-design · **E** language models proposing designs or
plans checked in simulation · **F** sequential manipulation, pivoting and regrasping with the environment.

| # | paper (first author, year) | venue | method | overlap with this project | limitation relative to this project | link |
|---|---|---|---|---|---|---|
| A1 | Chavan-Dafle, 2014: *Extrinsic Dexterity: In-Hand Manipulation with External Forces* | ICRA 2014 | 12 hand-scripted, open-loop regrasp actions that use gravity, external contacts and dynamic arm motion; over 1200 trials on 3 objects | Defines intrinsic vs extrinsic dexterity, the split in our research question; a simple gripper gains capability from the environment | Regrasps only (the object stays in the hand); primitives are hand-designed; no demonstration; no account of which tasks stay out of reach | [CMU RI](https://www.ri.cmu.edu/publications/extrinsic-dexterity-in-hand-manipulation-with-external-forces) |
| A2 | Eppner, 2015: *Exploitation of environmental constraints in human and robotic grasping* | IJRR 34(7) | Analysis of human grasps plus robot experiments with several hands; surfaces, edges and walls exploited through motion in contact | Environmental constraints counteract state uncertainty, and humans use them more under perceptual uncertainty: prior support for H4; maps human strategies onto robots | Grasping only; one strategy per constraint type; no reassignment from a multi-finger demonstration; no failure boundary | [DOI](https://doi.org/10.1177/0278364914559753) (publisher blocks scripts), [open access](https://depositonce.tu-berlin.de/items/ec161341-6477-4b57-927f-43fb98fa3942) |
| A3 | Hou, 2020: *Manipulation with Shared Grasping* | RSS 2020 | Object held by hand and environment contacts together; enumerates every feasible contact mode, computes controls, picks the most robust; planar, quasi-static, Coulomb friction | **Closest to H1:** fewer hand contacts are needed because environment contacts take their place; a robustness margin decides, like our robust selection | Planar; no demonstration; environment geometry is given, not designed; no tools | [arXiv 2006.02996](https://arxiv.org/abs/2006.02996) |
| A4 | Zhou, 2022: *Learning to Grasp the Ungraspable with Emergent Extrinsic Dexterity* | CoRL 2022 | Model-free RL; a parallel gripper pushes a too-wide object against a wall, rotates it and grasps it; zero-shot sim-to-real, 78 % | Same task class as our oversized box (A1–A2) with a wall or stop, same gripper type | Contact structure is implicit (no roles); per-task training; wall placed by hand; no teacher | [arXiv 2211.01500](https://arxiv.org/abs/2211.01500) |
| A5 | Wu, 2024: *One-Shot Transfer of Long-Horizon Extrinsic Manipulation Through Contact Retargeting* | arXiv | One demonstration prescribes a primitive sequence (push, pull, pivot, grasp); contact requirements become state constraints, IK finds intermediate goals in the new scene; 80.5 % on hardware, 4 tasks, 10 objects, 6 environment configurations | **Threat:** demonstration → sequence of extrinsic contacts → new scene; their finding that contact retargeting is what makes primitives compose parallels our role allocation | Demonstration and robot use the same arm-gripper system; primitives hand-designed; the environment varies but is not designed; no dexterous-hand teacher | [arXiv 2404.07468](https://arxiv.org/abs/2404.07468) |
| B1 | Aceituno-Cabezas, 2020: *A Global Quasi-Dynamic Model for Contact-Trajectory Optimization in Manipulation* | RSS 2020 | Mixed-integer convex contact-trajectory optimisation with alternating sticking contacts; global optimality and infeasibility detection | Decides which contacts stick when, i.e. role allocation; infeasibility certificates are what an H5 boundary needs | Simplified environment geometry; no demonstration; no tool or fixture choice | [RSS proceedings](https://roboticsproceedings.org/rss16/p047.html) |
| B2 | Cheng, 2022: *Contact Mode Guided Motion Planning for Quasidynamic Dexterous Manipulation in 3D* (CMGMP) | ICRA 2022 | RRT whose extensions follow automatically enumerated contact modes; quasi-static and quasi-dynamic 3D; 14 tasks; open-loop real-robot checks | **Threat on the planner:** our transition search + wrench LP is a coarser version of the same idea; H3's mode connectivity is what the tree explores | No demonstration; effector and environment fixed per task; no comparison across resources | [arXiv 2105.14431](https://arxiv.org/abs/2105.14431) |
| B3 | Pang, 2023: *Global Planning for Contact-Rich Manipulation via Local Smoothing of Quasi-dynamic Contact Models* | T-RO 2023 | Smoothed, differentiable quasi-dynamic contact model inside a sampling-based global planner; results comparable to RL at far lower compute | Alternative to our discrete transition search and to CEM in physics | No demonstration; no tool or fixture choice | [arXiv 2206.10787](https://arxiv.org/abs/2206.10787) |
| B4 | Cheng, 2024: *Enhancing Dexterity in Robotic Manipulation via Hierarchical Contact Exploration* (HiDex) | RA-L 2024 | MCTS over (1) object motion and environment contact modes, (2) robot contacts, (3) path evaluation and control; in-hand and extrinsic; 7 hand configurations, 15 scenarios, 8 tasks on 2 robots | **Closest planner:** plans environment and robot contacts jointly across hand configurations, the setting of H1, H3 and H5 | No demonstration; environment is not designed; the abstract reports no resource-vs-coverage boundary | [arXiv 2307.00383](https://arxiv.org/abs/2307.00383) |
| C1 | Qin, 2022: *DexMV: Imitation Learning for Dexterous Manipulation from Human Videos* | ECCV 2022 | Human video → 3D hand and object poses → retargeted demonstrations for a multi-finger robot hand in simulation → imitation + RL | Human-hand teacher in simulation, as ours | Target is another multi-finger hand: contacts copied, not reassigned; no environment or tool roles | [arXiv 2108.05877](https://arxiv.org/abs/2108.05877) |
| C2 | Lakshmipathy, 2022: *Contact Transfer: A Direct, User-Driven Method for Human to Robot Transfer of Grasps and Manipulations* | ICRA 2022 | Transfers grasps and in-hand manipulation sequences through contact areas; no training, no assumption on hand morphology | Contact-level rather than joint-level transfer, the representation we also use | Hand → hand; contacts stay on the manipulator; no environment, tools or re-sequencing | [arXiv 2110.15532](https://arxiv.org/abs/2110.15532) |
| C3 | Mandi, 2025: *DexMachina: Functional Retargeting for Bimanual Dexterous Manipulation* | ICML 2026 | RL tracks object states from human hand-object demonstrations, helped by virtual object controllers that decay; benchmark over several hands for a functional comparison of hardware designs | "Track the object, not the hand" is our goal / trajectory arm; the hardware comparison is a precedent for H5 | Dexterous hands only; no environment or tool substitution; tracking cannot work where the robot cannot move the object the hand's way (our A3) | [arXiv 2505.24853](https://arxiv.org/abs/2505.24853) |
| C4 | Yang (Lujie), 2025: *Physics-Driven Data Generation for Contact-Rich Manipulation via Trajectory Optimization* | arXiv | A few VR human demonstrations → optimisation-based retargeting + trajectory optimisation to other embodiments and physics → diffusion policies; zero-shot on bimanual iiwa arms | Physically consistent retargeting of contact-rich demonstrations to a different body (floating hand → bimanual arms) | Target bodies can still reproduce the demonstrated contacts; no reassignment to fixtures or tools; no feasibility boundary | [arXiv 2502.20382](https://arxiv.org/abs/2502.20382) |
| C5 | Lum, 2025: *Crossing the Human-Robot Embodiment Gap with Sim-to-Real RL using One Human Demonstration* | CoRL 2025 | One RGB-D human video → object pose trajectory as an embodiment-agnostic reward + pre-manipulation hand pose → RL in simulation → real robot | Object-centric reward is our goal / trajectory teacher information; includes non-prehensile and multi-step tasks | Dexterous robot; assumes the demonstrated object motion is reachable; no environment substitution | [arXiv 2504.12609](https://arxiv.org/abs/2504.12609) |
| C6 | Yang (Zihao), 2026: *Dexterous Robot Manipulation from Human Demonstrations via Contact-Anchored Retargeting and Residual Policy Learning* | arXiv (tech. report) | A simulated human hand refines mocap into contacts and forces; a hand-shape-agnostic contact objective maps them to four robot hands; residual RL | Physics-refined human teacher whose contacts transfer across morphologies, close to our MANO physics teacher + role abstraction | Hand → hand only; contacts go to robot fingers, never to the environment or tools | [arXiv 2609.24093](https://arxiv.org/abs/2609.24093) |
| C7 | Li (Xing), 2026: *From a Single Demonstration to a General Policy for Contact-Rich Manipulation* | arXiv | One demonstration abstracted into environmental-constraint primitives (constraint types and transitions); exploration, targeted human corrections, compliant execution; 7 real multi-stage tasks, > 90 % | **Threat:** same thesis as H2: what transfers from a demonstration is the sequence of environmental constraints and their transitions, not the trajectory | Same embodiment (no hand → gripper substitution); no tool or fixture design | [arXiv 2605.17601](https://arxiv.org/abs/2605.17601) |
| C8 | Huang (Bo-Ruei), 2026: *Beyond the End-Effector: Learning Whole-Arm Contact Manipulation from Human Demonstrations* | arXiv | Robot-agnostic contact trajectory from 10 bare-hand human demonstrations; a quasi-static surface-contact optimiser picks which arm link and point make each contact; 78 % vs 33 % for a link-pose baseline | **Threat (Oct 2026):** a human contact reassigned by optimisation to a different robot body part, which is role reassignment within the robot | Reassignment only to the robot's own links; no fixtures or tools; no feasibility boundary | [arXiv 2610.17802](https://arxiv.org/abs/2610.17802) |
| D1 | Li (Mengxi), 2023: *Learning Tool Morphology for Contact-Rich Manipulation Tasks with Differentiable Simulation* | ICRA 2023 | Differentiable simulation optimises tool shape from a task objective only; continual learning over task variations; rope winding, **box flipping**, scooping; real-robot tests | Tool as a replacement effector for box flipping (our A2) | Continuous shape design for one task at a time; no fixtures; no demonstration; no comparison with a dexterous hand | [arXiv 2211.02201](https://arxiv.org/abs/2211.02201) |
| D2 | Liu (Ziang), 2023: *Learning to Design and Use Tools for Robotic Manipulation* | CoRL 2023 | A designer policy outputs a tool per task goal; a design-conditioned controller uses it; real robot | Joint choice of "which tool" and "how to use it" | Learned per task family; no environment fixtures; no teacher | [arXiv 2311.00754](https://arxiv.org/abs/2311.00754) |
| D3 | Guo, 2024: *Learning to Design 3D Printable Adaptations on Everyday Objects for Robot Manipulation* | ICRA 2024 | Designs 3D-printable add-ons for hard-to-handle objects; design and control as a dual MDP; Franka validation | Changing the world instead of the robot so a simple gripper succeeds, the nearest thing to fixture design we found | Adaptations are attached to the object, not passive fixtures in the scene; no demonstration | [NSF PAR](https://par.nsf.gov/biblio/10521415) |
| E1 | Xu (Mengdi), 2023: *Creative Robot Tool Use with Large Language Models* (RoboTool) | arXiv | LLM Analyzer → Planner → Calculator → Coder writes Python for creative tool use under implicit physical constraints | An LLM decides how objects serve as tools, the job of our LLM proposer | LLM output runs directly; no physics verification loop; no fixture design | [arXiv 2310.13065](https://arxiv.org/abs/2310.13065) |
| E2 | Wang (Yufei), 2024: *RoboGen: Towards Unleashing Infinite Data for Automated Robot Learning via Generative Simulation* | ICML 2024 | Foundation models propose tasks, generate simulated scenes and supervision; propose-generate-learn loop | Model-generated scenes with the simulator as judge | Generates tasks for training data, not designs that make a fixed hard task feasible | [arXiv 2311.01455](https://arxiv.org/abs/2311.01455) |
| E3 | Goldberg, 2024: *Blox-Net: Generative Design-for-Robot-Assembly Using VLM Supervision, Physics Simulation, and a Robot with Reset* | arXiv (ICRA 2025 camera-ready on the authors' lab site) | GPT-4o proposes block designs and picks one; physics-simulation perturbations refine it for constructability; a robot assembles it | Same loop structure as our design step: a language model proposes, physics refines and verifies | Designs a structure from a text prompt; no manipulation strategy; no demonstration | [arXiv 2409.17126](https://arxiv.org/abs/2409.17126) |
| E4 | Gao, 2026: *VLMgineer: Vision Language Models as Robotic Toolsmiths* | ICLR 2026 | A VLM writes tool geometry and action plans; evolutionary search in simulation refines both; 12-task RoboToolBench; beats human-specified designs; real-robot transfer | **Closest to our design step (a):** a model proposes the tool and its use, simulation decides | Free-form tool geometry, not fixture placement; no demonstration or contact roles; a large VLM, not a local 8B model | [arXiv 2507.12644](https://arxiv.org/abs/2507.12644) |
| E5 | Çiçek, 2026: *CoRAL: Contact-Rich Adaptive LLM-based Control for Robotic Manipulation* | RSS 2026 | The LLM writes cost functions for MPPI; VLM priors on mass and friction + online identification; includes flipping objects against walls through extrinsic contacts | LLM in the loop of a sampling planner (like our CEM) on extrinsic contact-rich tasks | The LLM shapes costs, not the tool or environment; no demonstration | [arXiv 2605.02600](https://arxiv.org/abs/2605.02600) |
| F1 | Hou, 2018: *Fast Planning for 3D Any-Pose-Reorienting using Pivoting* | ICRA 2018 | Reorients 3D objects on a table with a two-finger gripper by pivoting and compliant rolling on the support; fewer contact changes than pick-and-place | Sequential reorientation through table-supported pivots, as in our tip and flip tasks, with the table in the support role | The gripper must grasp the object; no oversized objects, tools or fixtures; no demonstration | [CMU RI](https://www.ri.cmu.edu/publications/fast-planning-3d-pose-reorienting-using-pivoting) |
| F2 | Toussaint, 2018: *Differentiable Physics and Stable Modes for Tool-Use and Manipulation Planning* | RSS 2018 | Logic-geometric programming: task-and-motion planning with stable kinematic modes and differentiable impulse-exchange primitives; physical puzzles with tools; compared with human behaviour | Sequential tool use through stable modes (H2); the mode sequence is what our transition search builds | No simulator check of robustness; no demonstration-to-robot transfer; no fixture design | [RSS proceedings](https://www.roboticsproceedings.org/rss14/p44.html) |
| F3 | Chavan-Dafle, 2018: *Regrasping by Fixtureless Fixturing* | CASE 2018 | Push the grasped object against an environment contact so it is held while the fingers slide; pushes robust to inertia, grip force and friction uncertainty; sampling-based tree of reachable grasps | The environment acts as a temporary finger inside a sequence (H1 + H2) | In-hand regrasps only; no demonstration; environment features given | [arXiv 1809.08522](https://arxiv.org/abs/1809.08522) |

Also checked but left out for length: SCSP, simultaneous contact selection and planning (Zhang 2026,
[arXiv 2605.27972](https://arxiv.org/abs/2605.27972)); CoMET, GPU-parallel contact-mode evaluation (Li & Chalvatzaki
2026, [arXiv 2609.21803](https://arxiv.org/abs/2609.21803)); BiNoMaP, bimanual non-prehensile primitives from human
video for parallel grippers (Zhou & Jia 2025, [arXiv 2509.21256](https://arxiv.org/abs/2509.21256)); ExDex, a
dexterous hand using extrinsic dexterity (Wang 2025, [arXiv 2503.23120](https://arxiv.org/abs/2503.23120));
Tool-as-Interface (Chen 2025, [arXiv 2504.04612](https://arxiv.org/abs/2504.04612)); Text2Robot (Ringel 2024,
[arXiv 2406.19963](https://arxiv.org/abs/2406.19963)).

### What this project adds, and what it does not

**Hypotheses against the literature**

Conclusion: H1 and H2 are established in principle. H3 is implicit in every contact-mode planner. Only H5, and H1 in
its "from a multi-finger teacher, to fixtures and tools" form, can be contributions. Even those need the boundary maps
to land.

| hypothesis | already established? | closest papers | what would be new here | project evidence so far |
|---|---|---|---|---|
| H1 roles reassignable at a robustness cost | Yes in principle, for hand → environment | A1, A3, F3 | Reassignment *from a multi-finger teacher* to a gripper, tools and fixtures under one planner, with the robustness cost measured | Box tip 0/12 on the open table → 12/12 with a stop; success 0.68 → 0.33 at friction ×0.6 (fragile) |
| H2 sequential with stable intermediates replaces simultaneous control | Yes for pivoting, regrasping and stable-mode planning | F1, F2, A5, C7 | A paired comparison with a simultaneous multi-finger teacher on the same goal; tool changes inside one plan | Tile: spatula → hook 10/12 (one seed) where every single effector fails |
| H3 connectivity, not feasible modes, limits dexterity | Implicit: planners search mode graphs | B2, B4, B1 | Only if connectivity is measured and predicts success better than feasible-mode counts across resource sets | Not measured |
| H4 passive constraints lower the needed precision | Qualitative support for grasping | A2, F3 | A controlled sweep of sensing / actuation noise with and without fixtures | Untested; the friction result points the other way for stop-based plans |
| H5 resource-dependent boundary, some classes stay out of reach | Partly: function-based hardware comparison | C3, B4 | Resources = fixtures and tools for one gripper; boundaries over object and environment parameters | Sweeps started this week; plate flip, ball stairs and the wall students at 0 so far (planner and controller limits, not yet boundaries) |

**A. Extrinsic dexterity and shared grasping**

The capability is not new. Shared grasping (A3) already trades hand contacts for environment contacts and picks the
most robust mode, and Zhou & Held (A4) solve the oversized box against a wall with the same gripper type. This project
adds a dexterous teacher as the source of the roles, several kinds of resource (stops, walls, rails, three tools) under
one planner, and tasks where only a *sequence* of resources works. It adds no hardware evidence, and its fixture-based
plans are less robust to friction than the extrinsic-dexterity literature's open-loop successes would suggest.

**B. Contact-mode planning**

Our planner is engineering on top of this cluster, not a contribution. The resting-state graph with one contact per
action is coarser than CMGMP (B2) or HiDex (B4), and it cannot express the plate's mid-action contact switch. The
defensible use is the planner as a *measuring instrument*: the same search run across resource sets to map feasibility
(H3, H5). HiDex already compares hand configurations this way, so only the fixture and tool axis is new.

**C. Retargeting human demonstrations and cross-embodiment transfer**

Every paper found keeps the contact on the robot (fingers, hand, arm links) or keeps the embodiment. Object-centric
retargeting (C3, C5) is our goal / trajectory arm, and by construction it cannot help where the robot cannot move the
object the way the hand did (our in-air box turn). We add reassignment of contacts to non-robot bodies and a measured
test of which teacher information helps. That test's answer is weak so far: subgoals +26 and the physics arm +21 of
144 held-out starts over goal only at a one-candidate budget, nothing at the default budget, one seed. Our teachers are scripted MANO
hands in simulation, not recorded human behaviour, so C1, C5 and C8 are ahead on real human data.

**D. Tool and environment co-design**

Tool design by optimisation or learning exists (D1 includes box flipping; D2 learns designer and user policies).
Changing the world rather than the robot exists as object adaptations (D3). We did not find a paper that places passive
scene fixtures (stops, walls, rails) for a manipulation task from roles derived from a demonstration; that is our step
(a). It is a small discrete design space (one effector from five, 0–2 parametric fixtures), much simpler than D1–D2's
shape design, and it does not design tool geometry at all.

**E. Language models proposing designs or plans checked in simulation**

The loop "a language model proposes, physics verifies" is established (E2, E3, E4). VLMgineer (E4) does it for tools
and actions together. Our LLM proposer is a component, not a contribution. Its value is only what it adds over the
random and rule proposers at an equal verification budget. A local Qwen3-8B is weaker than the GPT-4o-class models in
E3–E4, so neither a win nor a loss transfers to their setting without saying so.

**F. Sequential vs simultaneous manipulation, pivoting and regrasping**

Sequential manipulation through stable intermediate states has long been standard (F1, F2, F3; also A5, C7). We add
the explicit pairing: the same goal reached by a simultaneous multi-finger teacher and by a sequential student, plus
tool changes inside one plan. We have not yet measured the time or robustness cost of the sequential replacement beyond
one friction perturbation.

### Unresolved questions and disagreements

- **Is "contact role" new, or a relabelling?** Support, pivot and drive map onto contact modes plus wrench direction.
  Shared grasping (A3), CMGMP (B2) and HiDex (B4) already plan which body supplies which contact. The role vocabulary
  earns its place only if it transfers across embodiments better than raw contact modes, which is untested.
- **H3 may be true by definition.** Every mode-graph planner already treats reachability as the limit. H3 becomes a
  finding only if a connectivity measure, computed before planning, predicts the boundary maps.
- **H4 against our own data.** Eppner et al. (A2) report that environmental constraints absorb uncertainty. Our
  stop-based plans lose half their success at friction ×0.6. Both can be true (precision vs parameter robustness), but
  the project has not separated them.
- **Does the teacher matter at all?** Wu et al. (A5) and Li & Brock (C7) treat the demonstration's contact structure as
  the key. Our measured value of the teacher is a ranking prior that disappears at the default budget. A reviewer can
  argue that the design + planner pipeline would work as well with the goal alone.
- **Fixture design may exist outside robotics venues.** Our searches found passive-gripper design (Kodnongbua 2022,
  *Computational Design of Passive Grippers*, ACM TOG, [arXiv 2306.03174](https://arxiv.org/abs/2306.03174)) and
  household fixtures (Mei 2024, *FabHacks: Transform Everyday Objects into Functional Fixtures*,
  [arXiv 2401.15279](https://arxiv.org/abs/2401.15279)), not task-driven fixture placement for manipulation. Manufacturing fixture-design
  literature was not searched; absence of evidence is not novelty.
- **Comparison fairness.** Our tasks are chosen so a gripper cannot solve them alone, and fixtures sit in a parametric
  family we wrote. Papers in A and D choose tasks the other way. Boundary maps are only as general as these families.
- **Simulation only.** Every project number is PhysX simulation with normal-force contact reporting. Most papers in
  A, C and D show hardware. The two planned real-robot checks (stop tip, staged-stop flip) have not started.

## Alternative methods

**Conclusion: keep the physics-verified search as the backbone. Make the boundary map the contribution. Spend the next effort on the design search (which fixtures, where) and on closed-loop robustness, not on better teachers or bigger language models.**

| approach | what it would show | implementation cost | expected value | main risk |
|---|---|---|---|---|
| **A. Boundary map with physics-verified designs (current pipeline)** | which task classes a gripper + tools + fixtures reaches, why the rest fail (no transition, no feasible contact, execution) | low: everything exists; more seeds and families | high: the only part not already in the literature (related work: shared grasping, HiDex) | single seeds; simulation only; hand-made task families |
| **B. Learned design proposer (LLM or VLM) with simulation in the loop** | whether language priors find working tools / fixtures faster than rules or random draws | low–medium (local models run); medium for an iterative loop with feedback | medium: a component, not a contribution (VLMgineer, Blox-Net, RoboGen already close the loop) | equal-budget comparisons are noisy with 3 designs per task; names may leak semantics |
| **C. Optimise the fixture design (continuous parameters) inside the search** | optimal placements; sensitivity of success to placement | medium: CEM over fixture parameters around the screen | medium–high: turns "is there a design" into "how large is the set of working designs", a robustness measure for H1 / H4 | screen cost (≈ 3 min per design) multiplies |
| **D. Closed-loop policy (RL / MPC) on the found contact strategies** | whether the robustness cost of H1 is a property of the substitution or of the open plan | high: training per task | high for H1 / H4 claims; needed before any real-robot test | confounds the question with controller quality |
| **E. Teacher-driven transfer (keep the hand's roles and timing as constraints)** | whether the demonstration adds information beyond the goal | low (arms exist) | low: oct28 showed the teacher helps only as a ranking prior under a one-candidate budget | repeats a weak result |

Approach A is cheap and answers the research question directly. C strengthens A, because a design that works only at one exact placement is a weaker substitution than one that works over a range. B is worth keeping as one comparison arm, not as the paper's claim. D is the right second step before hardware. E should stop.

## Recommended direction

**Recommendation: make the resource-dependent boundary map the paper (approach A), strengthen it with placement-robustness sweeps (C), and keep the design proposers as one comparison, not the contribution.**

| rank | approach | why | measurable success criterion |
|---|---|---|---|
| 1 | **A. Boundary map** (task families × resource levels, physics-verified) | the only result not already in the literature; the box family already shows complementary regions (grasp / stop / spatula) and a measured robustness cost | ≥ 3 task families, 5 seeds per cell, a boundary that moves with resources (Wilson 95 % intervals not overlapping across at least one boundary per family) |
| 2 | **C. Placement-robustness of designs** | turns "a design exists" into "how large is the set of working designs"; the first pass found a 2 cm working band for low stops (box tip, turn) | the fraction of a fixture's parameter box that keeps ≥ 9/12, reported per task; a stop whose working region is wider than 1 cm |
| 3 | **Fix accessibility in the executor** (collision-aware approach) | the ball fails before the planned contact; until this is fixed, its boundary measures the executor, not extrinsic dexterity | ball family: any cell ≥ 6/12, or traces showing the planned contact is reached and the failure is elsewhere |
| 4 | **B. LLM proposer with simulation feedback** | at equal budget, rules and the named Qwen2.5 matched the hand on 2–3 tasks; a feedback loop is cheap to add | beats the rule proposer on ≥ 2 tasks at equal screens, 3 seeds |
| 5 | **D. Closed-loop policy** | needed before hardware; the open-loop result (H4) says filtering matters more than feedback gain | robustness ≥ hand robustness on one box task |

Stop approach E (more teacher information) for now. oct28 showed the teacher helps only as a ranking prior, and this stage did not need the teacher to find the strategies, except as input to the rule proposer.

## Decisive experiments

**Conclusion: three experiments decide whether the boundary claim holds.** Run them in this order. Each has a baseline, a control and a go / no-go criterion.

| # | experiment | baselines and controls | metric | go / no-go |
|---|---|---|---|---|
| 1 | **Seeded boundary maps.** Box size × friction (8 cells, 4 students; 3 seeds done this stage, extend to 5); add μ 1.0 and a 5th size; add one non-box family (a cylinder lying → standing) | gripper alone (R0) as the lower baseline, the MANO teacher on the same starts as the upper reference; 5 seeds per cell | held-out success with Wilson 95 % intervals; union coverage per resource level | **go** if ≥ 1 boundary per family is separated by non-overlapping intervals; **no-go** for the boundary claim if seed variance swamps every difference (as the 7/12 vs 12/12 single-run spread warns) |
| 2 | **Placement-robustness of the working designs** (*first pass done this stage: go on box tip and turn, plate inconclusive; see Placement robustness*). Next: seeds, low friction, box flip's staged stops, plate with walls on both sides | the hand-made placement (1 mm, 12 mm) as the reference point; random placements as the control | fraction of the grid with ≥ 9/12; the same under friction ×0.6 | **go** (H1 "substitution is robust") if the working region is ≥ 1 cm wide in offset at nominal friction; report as negative if it collapses to a point |
| 3 | **Accessibility vs physics on the ball and plate.** Collision-aware approach (approach from the travel direction, keep the arm outside a margin around the object); ball start 10 cm further from the base | current executor (approach knocks the ball) as baseline; ball with damped rolling as a control | fraction of rollouts in which the planned contact is reached before the object moves > 2 cm; held-out success | **go** if the planned contact is reached in ≥ 90 % of rollouts; then any remaining failure is a physical boundary, otherwise the ball result stays an executor limitation |

**Secondary experiments, after these three:**
- the design proposers with simulation feedback (3 seeds, equal screen budget);
- H4 with correlated perception noise (a random walk instead of white noise);
- the teacher under the same control degradations (needs a hand tracker, not the scripted program).

## Action plan

**Conclusion: next week is seeds, placement sweeps and the approach fix, in that order.**

1. **Seeds.** Run seeds 3–4 for the 17 cells of the seed check and for the box-boundary cells, which have 3 seeds each after this stage (≈ 100 runs, ≈ 3 h on this machine). Add seeds 1–2 to the ball and plate families. Report Wilson intervals in the heat tables.
2. **Placement sweep, second pass** (experiment 2). The first pass (grid design files `results/crt/design/<task>/grid_*.json`, `jobs/oct29_c.txt`) gave a 2 cm working band for stops on box tip and turn. Next:
   - seeds 1–2 for the band;
   - friction ×0.6;
   - the staged second stop of the box flip;
   - the plate with walls on both tipping sides.
3. **Collision-aware approach** in `bdex.gct.controller.Tracker` (the free-space approach waypoints). Re-run the ball family and the plate family, and log "object moved > 2 cm before first planned contact" per rollout.
4. **One new family:** a cylinder lying → standing, which needs a pivot on a curved edge. It is the first test of whether the boundary conclusions transfer beyond boxes.
5. **Docs.** Turn the boundary tables into a figure with intervals; keep docs/oct29 as the method reference.

**Do not build yet:**
- an iterative LLM designer (wait for the placement sweep, which says whether design search is even the bottleneck);
- RL / closed-loop policies (the open-loop result says the executor's noise handling comes first);
- new teacher variants or demonstrations;
- hardware experiments (the ball result shows the executor's approach is not trustworthy near large objects).

## Caveats

**Conclusion: every number is from simulation, and almost every cell is a single run. The seed check covers only 17 cells; treat any difference of a few starts as noise.**

- **Single runs.** CEM and robust-selection variance alone moved one cell from 12/12 to 7/12 with the same sequence (H2). Seeds 1–2 exist only for the cells in the seed check.
- **Simulation only.** SAPIEN / PhysX CPU, 500 Hz. The MANO teacher is a scripted program optimised in the same simulator, not a recorded human.
- **The teacher comparison (H1) is unequal by construction:**
  - the hand's drives are force-limited, so the students' 80 N rule does not apply to it;
  - the teacher ran on 12 starts, most students on 8 (oct28);
  - neither side re-plans.
- **Ball and plate measure the executor as much as the physics.**
  - The ball is displaced by the arm's free-space approach before the planned contact (traces).
  - The plate plans tip it twice over its long edge, and no student, design or thickness up to 50 mm makes that reliable.
  - Neither is a clean statement about extrinsic dexterity yet (experiment 3).
- **Design comparison:**
  - Equal budget is 3 designs per proposer and task, with only the best-screened design planned in full. A proposer with one bad full run on a task counts as a failure there.
  - The two LLMs are small local models (Qwen3-4B-Thinking-2507 with its thinking cut at 2000 tokens; Qwen2.5-7B-Instruct), 4-bit, one sample per task and variant.
  - Qwen3-8B did not fit the 8 GB GPU next to the simulator.
  - Numbers outside the allowed ranges were clipped and malformed JSON recovered item by item; both are counted in the validity table.
- **Planner change mid-project.** v3 (slide into a fixture edge) was introduced after the first design screens. All design screens and the re-planned hand students use v3. Hand students without fixtures and the ball keep their oct28 runs, which v3 cannot change.
- **H4 noise models** are white per-step noise and a constant bias; real perception noise is correlated.
- **Box boundary.** The μ 1.0 column was cut to fit the 12 h budget. Object mass is fixed across sizes, so geometry and friction are the only variables (a real 16 cm box would be heavier).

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

## Final quality check

1. **Can a reader understand the research decision in two minutes?** Yes. The executive verdict states the decision: make the resource-dependent boundary map the contribution, with placement sweeps and an approach fix next, and keep the design proposers as a comparison. Its reasons and its three risks are listed beside it.
2. **Can a reviewer identify the novelty relative to the closest papers?** Yes. Shared grasping (2020) and HiDex (2024) cover role substitution and joint contact planning, and VLMgineer (2026) covers LLM design checked by simulation (related work, conclusion paragraph). The claimed novelty is the measured boundary: which resources reach which task classes, and the failure class for the rest.
3. **Can a student identify the next three experiments?** Yes: seeded boundary maps, fixture-placement robustness, and a collision-aware approach on the ball and plate. Each has a baseline, a control, a metric and a go / no-go rule.
4. **Are all important failures and caveats visible?** Yes, in the executive verdict, the boundary section and the caveats:
   - the ball and plate failures, and the rejected non-rolling-frame fix;
   - the rule proposer's duplicated flip stops;
   - the LLMs' never choosing a grasp;
   - Qwen3-8B not fitting the GPU;
   - single runs and seed variance;
   - the unequal teacher comparison.
5. **Does every recommendation have a reason and a measurable success criterion?** Yes: the recommendation table gives both for each of the five ranked approaches.
