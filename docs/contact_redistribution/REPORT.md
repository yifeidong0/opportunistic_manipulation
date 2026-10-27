> **2026-10-27 08:45.** This report covers the (W, V, M) stage up to 2026-10-26 noon and stays the source of page 9fa8YZJc8KcD8X68VL6i6e. The next stage
> (geometry-general planner, four teachers, information ablation) has its own report `docs/gct/REPORT.md` and page 3UtTTLpcHbiRZeUN94XTPv.

# Borrowed Dexterity: functional contact redistribution from dexterous hands to simple grippers — research report

*Status 2026-10-26 12:20 CET. Authoritative source for the web page (`results/wvm_site`). Every number below is measured in simulation on held-out starts unless marked as literature or inference. Logs: `RESULTS_WVM.md` (chronological), `RESULTS_DEXCANVAS.md`, `RESULTS_ZH.md`; method as implemented: `METHOD.md` §10.*

## 1. Executive verdict

**The direction is promising and the evidence for its first claim is strong; the second claim is supported but not yet decisive; the biggest risk is that the current planner cannot deliver robust or multi-phase contact strategies.**

- **Promising.** A simple parallel jaw obtains the effects a dexterous demonstration needed (a pivot, a driving moment, a bounded motion) from a table edge, a 5 mm stop, a wall or a grasped tool. The videos now draw measured fixture forces, so they show which fixtures are actually used. One tumble demonstration (9611) produced four verified strategies, including an extrinsic pivot: pushing the cube into a 5 mm stop. Over 15 seeds the demonstration-derived constraints choose that push on 29 of 30 runs and reach held-out 0.71 to 0.72, against 0.21 for task-derived constraints (paired: better on 25 seeds, worse on 2, p = 6 × 10⁻⁶) and 0.59 for goal-only (better on 10, worse on 5, not significant). One pivot-turn demonstration (9625) produced six strategies (open table, wall pivot, spatula, spoon, knife); the wall pivot, spoon and knife plans come from the goal-only planner. The earlier ledge and corner tumble clips never touched the fixture and are withdrawn as fixture strategies. See §3.1 and §3.3.
- **Established (measured).** *H1, physical-feasibility guidance*: on the tumble, only the arms seeded from the LP-screened candidate set ever succeed (18/20 and 15/20 seeds); goal-only, motion-only, motion+mode and a mirrored demonstration are 0/20 (Fisher p = 2 × 10⁻⁹). *H2, demonstration information*: demonstration-derived constraints beat task-derived ones on paired held-out success on 15 of 19 untied seeds (sign test p = 0.010), and a second, different demonstration reproduces this (12 of 16, p = 0.038); on the turn with a table-top teacher, planned and evaluated at the same 320-step horizon over ten seeds, 0.83 vs 0.38 for task-derived constraints (better on 8 of 10 seeds, p = 0.055) and no difference from goal-only (0.88). With a fixture that changes the strategy (a 5 mm stop the cube can pivot on), the demonstration-derived constraints beat the task-derived ones on 25 of 27 untied seeds (p = 6 × 10⁻⁶, 15 seeds × 2 variants) and select the extrinsic push on 29 of 30 runs.
- **Not established.** H2 on the planning-time metric (p = 0.20); a demonstration advantage over the *goal alone* on the turn (none: 0.83 vs 0.88); robustness beyond two plans (force-regulated loading raises perturbed success from 0.32 to 0.46 on the two best tumble plans, not yet re-planned under regulation); the 180° turn and the lying cylinder (no constrained arm succeeds); tool-mediated tumbles.
- **Biggest novelty threat.** Li & Brock (2026) abstract one demonstration into environmental-constraint primitives and transitions; Contact-Anchored Retargeting (2026) transfers object-side contact structure across hand morphologies; CMGMP (2021) and SCSP (2026) plan contact modes and locations without demonstrations. Our distinct claim must be *cross-embodiment redistribution*: separating the task-necessary wrench/motion/mode constraints from the demonstration's finger-specific realisation and recompiling them into a different contact-mode sequence for a gripper plus its environment. The three-letter representation itself is not the novelty.
- **Main implementation risk.** The student's edge press is a 2 mm-window strategy whose outcome depends on the contact solver; the fixed-phase-count CEM does not compose multi-phase strategies (180°, two tumbles, cylinder); the LP is uninformative where the feasible set is wide (any yaw), and ranking its candidates by minimal force selects marginal contacts (E1 negative; grasped tools 0/9).

## 2. Research question

**Hypothesis (falsifiable).** For a parallel-jaw student with environmental contacts, constraints extracted from one *non-prehensile* human demonstration — the required pivot moment W_required, the allowed motion subspace V and the contact-mode requirements M — raise the held-out success of a budget-matched planner above what the same constraints written from the task description alone give, *when the student's physically feasible contact set is narrow*; and they do not help, or hurt, when it is wide.

Broader vision (not tested here): that such constraints are the right interface for learning policies across embodiments and for sim-to-real transfer.

Terms. *Held-out success*: fraction of 32 unseen start poses on which the executed plan reaches the goal, is still, and the robot has retreated. *Budget-matched*: every arm runs the same planner with the same number of physics rollouts and the same seeds. *Arm*: one combination of constraint source (demonstration, task description, mirrored demonstration, none) and constraint level (V, V+M, W+V+M).

## 3. Current evidence

### 3.1 One demonstration, many student strategies (demonstrations)

@video[results/wvm/grid_tumble.mp4](One tumble demonstration (DexCanvas 9611, 5.2 cm cube: the thumb loads the far edge and flicks) and four student strategies on the 8.7 cm cube or a flat bar. Far-edge press against the table-edge pivot (demonstration-derived constraints). Push high on the opposite face into a 5 mm stop, which becomes the pivot: extrinsic dexterity, green arrows are the measured stop force (demonstration-derived constraints, held-out 0.97 for this plan). Flat bar flipped onto its narrow side and the far-edge press from task-derived constraints. Phase-aligned, slow motion; contact points and forces drawn on both sides.)

@video[results/wvm/grid_turn.mp4](One table-top pivot-turn demonstration (DexCanvas 9625) and six student strategies. Green arrows are measured wall forces, drawn only when the wall is touched. Open table: two side pushes. Demonstration-derived plan with a wall present: pushes alone, the wall is never touched. Goal-only plan that pivots the cuboid against the wall (up to 13 N on the wall). Grasped spatula, demonstration-derived plan with debounced M: the spatula pushes and the wall stops the cuboid. Grasped spoon, goal-only plan: pushes the cuboid into the wall (up to 35 N). Grasped knife, goal-only plan: pushes only, the wall is not touched.)

What is preserved across these strategies is the required pivot moment, the rotation subspace and the pivot-sticks requirement; every contact differs from the demonstration's.

::: details Each pair in full (teacher replay left, student physics right, timelines)
@video[results/wvm/demo_tumble_teacher_s3.mp4](Tumble, plain table, demonstration-derived plan (best of 20 seeds, held-out 0.34).)
@video[results/wvm/demo_tumble_stop.mp4](Tumble by pushing the cube into a 5 mm stop, demonstration-derived plan with the fixture requirement (seed 3, held-out 0.97). The stop is in contact on 122 of 163 frames, up to 19 N.)
@video[results/wvm/demo_tumble_ledge.mp4](Tumble with a 1.5 cm ledge present (held-out 0.06). The plan is the plain-table far-edge press; the ledge is never touched.)
@video[results/wvm/demo_tumble_corner.mp4](Tumble with a corner present (held-out 0.12). The plan is the plain-table far-edge press; neither wall is touched.)
@video[results/wvm/demo_tumble_bar.mp4](Flat bar flipped onto its narrow side (task-derived plan, held-out 0.12).)
@video[results/wvm/demo_yaw_cube_open.mp4](Turn on the open table, goal-only plan (held-out 1.0).)
@video[results/wvm/demo_yaw_cuboid_wall_teacher.mp4](Turn with a wall present, demonstration-derived plan (0.94 at 200 steps, 0.97 at 320). The plan never touches the wall: measured wall force 0 on every frame.)
@video[results/wvm/demo_yaw_cuboid_wallpivot.mp4](Turn that pivots the cuboid against the wall, goal-only plan (7 of 8 CPU starts at 320 steps; the wall carries more than 1 N on 5 of the 7 successes, median peak 27 N). In this clip the wall is in contact on 37 of 200 frames, up to 13 N.)
@video[results/wvm/demo_yaw_cube_corner.mp4](Turn with a corner present (held-out 1.0). The plan never touches either wall.)
@video[results/wvm/demo_yaw_spatula_wall.mp4](Turn with a grasped spatula, demonstration-derived plan with debounced contact transitions (held-out 0.59). The spatula pushes and the wall stops the cuboid at the end of the turn.)
@video[results/wvm/demo_yaw_knife_wall.mp4](Turn with a grasped knife, goal-only plan (earlier GPU-planned run 0.47; CPU-verified start). The wall is present but not touched.)
@video[results/wvm/demo_yaw_spoon_wall.mp4](Turn with a grasped spoon, goal-only plan (CPU-planned, held-out 0.72): the spoon pushes the cuboid into the wall, up to 35 N on the wall.)
@video[results/wvm/demo_yaw180_cuboid_wall.mp4](180° turn with a wall present, goal-only baseline (held-out 0.44); no constrained arm solves this task. The wall is not touched.)
![](results/wvm/demo_tumble_teacher_s3_timeline.png)
![](results/wvm/demo_yaw_cuboid_wall_teacher_timeline.png)
:::

### 3.2 How a strategy is generated

![](results/wvm/fig/pipeline.png)

1. *Demonstration → constraints.* Per rotating phase: W_required (the moment the contacts must produce about the instantaneous support edge: gravity's moment at onset, inertial headroom during the drive), V (axis, angle, drift bound fitted from the twist), M (one contact sticks as the pivot, one drives, allowed make/break count). The demonstrated finger forces are kept only as a diagnostic. The teacher's numbers are re-derived for the student's geometry (its own gravity moment, drift scaled by size).
2. *Student candidates and the wrench screen.* A contact atlas on the student's object (6 × 5 × 9 grid on a box; k-means surface patches on a mesh) and a linear program per candidate: can the effector at this contact, with the passive contacts available (table edge, wall, ledge, corner), produce W_required under friction, with passive contacts only resisting? The feasible set seeds the search. It is narrow for a tumble (20–45 of 270) and wide for a turn (224 of 270).
3. *Search in physics.* A cross-entropy search over push phases seeded from the feasible candidates, scored by PhysX rollouts with the constraints as costs; the plan is then verified on 32 held-out starts on the CPU solver (the GPU batch is a second solver).

::: details Candidate atlases and search curves per case
![](results/wvm/fig/tumble_jaw_none/atlas.png)
![](results/wvm/fig/tumble_jaw_ledge/atlas.png)
![](results/wvm/fig/tumble_jaw_stop/atlas.png)
![](results/wvm/fig/tumble_jaw_stop/cem.png)
![](results/wvm/fig/tumble_bar/atlas.png)
![](results/wvm/fig/yaw_jaw_wall/atlas.png)
![](results/wvm/fig/yaw_knife_wall/atlas.png)
![](results/wvm/fig/cylinder_jaw_none/atlas.png)
![](results/wvm/fig/tumble_jaw_none/cem.png)
![](results/wvm/fig/yaw_jaw_wall/cem.png)
:::

### 3.3 What has been measured

**Tumble (cube_dc1 8.7 cm, plain table), 20 planner seeds, 192 rollouts per arm, CPU PhysX.**

| arm | seeds with a planning success | held-out mean [Wilson 95%] | paired per-seed |
|---|---|---|---|
| goal-only; V; V+M (task or demonstration); mirrored demonstration | 0 / 20 (V, V+M: 0 / 10) | 0.00 | – |
| task-derived W+V+M | 15 / 20 | 0.055 [0.02, 0.20] | – |
| **demonstration-derived W+V+M** | **18 / 20** | **0.138 [0.05, 0.28]** | > task on 15 seeds, < on 4, tie 1 |

Fisher (planning success) vs goal-only: demonstration p = 2 × 10⁻⁹, task p = 4 × 10⁻⁷. Demonstration vs task: planning-success 18 vs 15, p = 0.20 (not significant); paired held-out sign test p = 0.010, mean difference +0.08. The mirrored demonstration (same numbers, wrong side) is 0/20, so the gain is information, not the extra cost terms.

**Same-object control (the teacher's own 5.2 cm, 0.08 kg cube), 5 seeds.** Task W+V+M 5/5 seeds, 0.06; demonstration 4/5, 0.03; mirrored 1/5, 0.02; goal-only one plan at 0.69. The light cube can be tipped by a side push: a wide feasible set, no demonstration advantage. The cross-size result above is therefore a case where the student's object makes the problem harder, not an in-distribution advantage.

**Turn 90° with a wall (cuboid_01 12 cm), 5 seeds, 384 rollouts per arm.** Same plans evaluated at the registered 200-step horizon and at 320 steps (the force-bounded plans push gently and were cut off before the "still" test).

| arm | source | 320-step held-out | 200-step |
|---|---|---|---|
| goal-only | – | 0.85 [0.68, 0.93] | 0.53 |
| V | task | 0.62 | 0.47 |
| V+M | DexCanvas 9625 (table-top pivot-turn) | 0.39 | 0.17 |
| **W+V+M** | **DexCanvas 9625** | **0.96 [0.84, 0.99]** | 0.29 |
| W+V+M | task description | 0.00 | 0.00 |
| W+V+M | synthetic airborne teacher | – | 0.00 |
| W+V+M | mirrored 9625 | 0.38 | 0.01 |

With an in-hand (airborne) demonstration the constrained arms removed every working plan (a 2 cm drift bound copied from a hand that holds the object). The 320-step column above re-scores plans that were *searched* at 200 steps; that favours the slower constrained plans. The fair protocol (E3) searches and evaluates at 320 steps:

**Turn 90° with a wall, E3: ten seeds, planning and evaluation at 320 steps.**

| arm | held-out mean [Wilson 95%] | seeds with a planning success | paired vs demonstration arm |
|---|---|---|---|
| goal-only | 0.88 [0.72, 0.95] | 10 / 10 | demonstration better on 4, worse on 3 (p = 0.50) |
| **demonstration-derived W+V+M (DexCanvas 9625)** | **0.83 [0.68, 0.93]** | 10 / 10 | – |
| task-derived W+V+M | 0.38 [0.23, 0.55] | 8 / 10 | demonstration better on 8, worse on 2 (p = 0.055) |
| mirrored demonstration W+V+M | 0.29 [0.16, 0.45] | 6 / 10 | – |

On the turn the demonstration-derived constraints beat the task-derived ones and match goal-only: the demonstration carries information beyond the task description, but the goal alone already suffices for a rotation that is easy to start. This is the statement to cite for the turn; the five-seed mixed-horizon table above is kept as the record of how the horizon artefact was found.

**Effector / fixture sweep (demonstration-derived W+V+M vs goal-only, 3 seeds each).** Tumble teacher: ledge 0.06 (1/3 seeds), corner 0.12 and 0.03 (2/3), wall 0, grasped spatula / knife / spoon 0 (tool presses time out or tumble only the planning start); goal-only 0 everywhere. Turn teacher 9625, 320-step horizon, 3 seeds each (demonstration-derived W+V+M vs goal-only, held-out per seed):

| student | demonstration W+V+M | goal-only |
|---|---|---|
| jaw, open table | 0.97 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 |
| jaw, corner | **1.00 / 1.00 / 1.00** | 0.66 / 0.84 / 0.88 |
| jaw, wall (5 seeds, §above) | 0.96 mean | 0.85 mean |
| grasped spatula + wall | 0 / 0 / 0 | 0.50 / 0.00 / 0.41 |
| grasped knife + wall | 0 / 0 / 0 | 0.00 / 0.00 / 0.28 |
| grasped spoon + wall | 0 / 0 / 0 | 0.31 / 0.00 / 0.72 |

With the jaw the demonstration-derived arm matches or beats goal-only on every fixture (corner: 1.00 vs 0.66–0.88). With a grasped tool it fails on every seed while goal-only succeeds on some. Diagnosis from the planning rollouts: the demonstration arm's first push is anchored on the LP's cheapest family (face 0 at 0.2 N), the tool never touches the wall (wall-contact flags 0 in 9/9 runs) and the peak tool force stays at 2–12 N; the goal-only plans that work push face 3 *into* the wall with 18–68 N. The minimal-force LP ranking selects a marginal contact that a tool cannot turn into a wall-assisted push, and the soft force bound keeps it marginal — the same failure mode as E1 (ranking by minimal force prefers contacts that are feasible on paper and weak in physics). Tool-aware candidates and a force target rather than a force bound are the listed fix, not a result. The grasped-tool clips in §3.1 are therefore goal-only plans (CPU-planned, verified starts); tool-aware candidates are a listed next step, not a result. A second diagnosis: M's transition limit counted raw contact flicker (10–42 changes per rollout against a limit of 6). Counting only changes that last at least 0.25 s, the demonstration-derived arm finds a spatula plan that pushes and lets the wall stop the cuboid (seed 0, held-out 0.59); spatula seed 1 and knife seed 0 stay at 0; the other tool seeds were killed by the out-of-memory daemon and are re-queued.

**Second demonstration (E4, DexCanvas 9610, a different on-table tumble; twenty seeds).** Demonstration-derived W+V+M 0.145 [0.07, 0.32], 18/20 seeds find the press, its mirrored spec 0/20; paired against the task-derived spec on the same seeds: better on 12, worse on 4 (sign test p = 0.038); against the first demonstration (9611, 0.138): better on 10, worse on 9 (p = 0.5). The demonstration advantage over the task description reproduces with a second, different demonstration, and the two demonstrations are indistinguishable.

**Extrinsic pivot: tumble against a 5 mm stop (E6, 15 seeds per variant, CPU, 32 × 6 rollouts per arm, 32 held-out starts).** Scene variant: a 5 × 5 mm stop 4.5 mm beyond the cube's face on the tipping side. A direct sweep first checked the mechanism: a push on the opposite face at 55–75 % of the height, 13–15 cm long and rising 0.15–0.4 rad, tips the cube against the stop on all three tested starts with 6–14 N on the stop; flat or short pushes do not. The planner first missed it for two reasons, both fixed as opt-in options. The LP modelled every side push as dragging the object down, which holds for flat pushes but not for a pad that rises with the face, so the push family was infeasible. The family-balanced prior shared one Gaussian across families, so a push was sampled with a press's height and direction. With the rising-push LP and a per-family mixture prior, same scene and options for every arm:

| arm | M requires fixture contact | held-out mean [Wilson 95%, pooled rollouts] | plans that push into the stop | paired vs task-derived (better / worse / tie) |
|---|---|---|---|---|
| **demonstration-derived W+V+M** | yes | **0.71 [0.67, 0.75]** | 15 / 15 | 13 / 1 / 1, p = 0.002 |
| task-derived W+V+M | yes | 0.21 [0.18, 0.25] | 12 / 15 | – |
| **demonstration-derived W+V+M** | no | **0.72 [0.68, 0.76]** | 14 / 15 | 12 / 1 / 2, p = 0.003 |
| task-derived W+V+M | no | 0.21 [0.17, 0.24] | 6 / 15 | – |
| goal-only | – | 0.59 [0.54, 0.63] | 13 / 15 | demonstration better on 10, worse on 5 (p = 0.30) |

Per seed (with requirement), demonstration: 0.22 0.75 0.44 0.97 0.81 0.97 0.88 0.47 0.66 0.69 0.66 0.97 0.59 0.66 0.97; task: 0.00 0.38 0.00 0.03 0.25 0.22 0.00 0.19 0.53 0.03 0.00 0.09 0.59 0.84 0.03; goal-only: 0.00 0.00 0.63 0.88 0.88 0.88 0.84 1.00 0.97 0.28 0.25 1.00 0.25 0.22 0.72. Pooled over both variants the demonstration arm is better than the task arm on 25 seeds and worse on 2 (p = 6 × 10⁻⁶). The stop opens the feasible set: goal-only goes from 0 / 20 seeds on the plain table to 0.59 here, and the demonstration is not significantly better than the goal alone. Without the fixture requirement the task-derived plans mostly fall back to the top press (9 of 15), which fails in this scene; with it they push into the stop but weakly. The demonstration arm needs no fixture requirement. The Wilson intervals pool rollouts and ignore the clustering by seed, so the paired per-seed tests are the primary evidence. Summary: `results/wvm/stop_summary.json` (`stop_summary.py`).

![](results/wvm/fig/tumble_jaw_stop/atlas.png)

Candidate screen on the stop scene with the rising-push LP (demonstration-derived spec, seed 3): 90 of 270 contacts are feasible, top presses and pushes high on the face opposite the stop; the CEM chose a push near the top edge of that face (circle), and the stop becomes the pivot.

**Negative results, kept.** 180° turn: no constrained arm in 5 seeds at K = 3, 64 × 6; goal-only 0.44 at K = 4, 64 × 12. Two consecutive tumbles (180° about x, K = 2): no arm in 3 seeds — the LP seeds only the first push and the fixed-phase search does not find the second far-edge press on the rotated cube. With the LP prior repeated through the predicted rotation and V's axis as a cost (position control): task-derived W+V+M 0.16 on seed 0, the first success of any arm on this task; every arm 0 on seed 3; the other seeds are re-queued after out-of-memory kills. Family-balanced LP prior (best two candidates per contact family): every plan is still a top press; it helps with the ledge (0.41 / 0.22 / 0.03 vs 0.00 / 0.06 / 0.00) and not elsewhere. Cause found later: that prior shares one Gaussian across families, and the LP rejected rising side pushes; with both fixed the strategy family does change (stop tumble above). Lying cylinder (mesh atlas, 24 patches): 0/3 seeds for every arm on both solvers; the LP cannot rank patches of a round body about z. Perturbation (±2 mm contact, ±0.1 friction, solver iterations ×2): the best tumble plans keep 3–4 of 5 conditions; the ±2 mm shift kills most. GPU replicate: same orderings as the CPU on the turn; 180° all zero.

**E1 (robust LP ranking), run tonight — negative.** Re-ranking the LP candidates by feasibility under sampled perturbations with an effector-footprint-inside-face proxy moved the chosen press 1 cm inward (h 0.82 vs 0.90) and *lowered* held-out success on the same ten seeds: 0.09 [0.03, 0.24] vs 0.18 [0.09, 0.35], planning successes 4/10 vs 10/10, worse on 8 of 10 seeds. The proxy mis-modelled the fragility: the far-edge press needs the edge, and what fails under a ±2 mm shift is the pad sliding over the edge while loading, not the pad overhanging at rest. E1's go/no-go criterion is not met; robustness has to come from execution or a proxy that models the loading phase. Softer arm gains alone make the press fail on every start (0.00 in twelve conditions), so compliance must mean force-controlled loading at the edge.

**D (force-regulated loading), positive.** During a top press the vertical command becomes an integrator on commanded penetration that tracks a target contact force once contact is made, the horizontal sweep is unchanged, and the force stop moves to the 80 N safety limit. Same two best plans, unchanged; 16 held-out starts per cell:

| condition (plan A / plan B) | position control | force-regulated, 15 N |
|---|---|---|
| nominal | 0.50 / 0.62 | 0.56 / 0.50 |
| contact +2 mm | 0.12 / 0.19 | 0.50 / 0.50 |
| contact −2 mm | 0.19 / 0.31 | 0.38 / 0.25 |
| friction ±0.1 | 0.44–0.62 | 0.50–0.62 |
| solver iterations ×2 | 0.19 / 0.19 | 0.50 / 0.25 |
| mean of the perturbed cells | 0.32 | 0.46 |
| max contact force | 136 N | 104 N |

12 N is too weak (0.14) and 20 N matches 15 N on average but peaks at 279 N. Planning under 15 N regulation (7 of 10 seeds so far): nominal held-out 0.12 (demonstration) and 0.10 (task), against 0.14 and 0.055 under position control. Regulation does not raise nominal success; its measured value is robustness to contact shifts.

@video[results/wvm/grid_pressforce.mp4](Same tumble plan with its contact shifted 2 mm, same held-out start. Left: position-controlled press — the pad slides off the edge and the cube stays (91° left). Right: force-regulated press at 15 N — the pad holds 10–13 N, follows the edge down while sweeping forward, and the cube tumbles (4° left). Over 16 starts with the +2 mm shift: 4 successes position-controlled, 9 regulated.)
 The press's 2 mm window and solver sensitivity are largely an execution artefact of position-controlled loading; samples are small (two plans) and planning under regulated execution is the next run.

**E5 (margin-ranked prior), negative.** Ranking LP candidates by slack instead of force picks mid-face presses (h 0.61–0.73): tumble 0.047 vs 0.178 on the same ten seeds (worse on 9); grasped tools on the turn 0/9 again. Neither minimal force nor maximal slack selects what physics rewards (the tumble needs the far edge; tools need the wall-side face pushed hard), so the ranking is not the lever for tools.

**Uncertain.** Whether a robust press exists for a flat pad at all (a wider pad or a ledge may change this); whether M written per task class (allowing contact breaks between pushes) rescues the turn's V+M arm; whether the demonstration advantage survives on objects the demonstration never touched beyond the bar (one object, one seed with a success).

**Evaluation lessons (measured, not inference).** The 40 N force stop made wall-turn plans brittle (goal-only 0.12 with it, 0.91 without); the 200-step horizon truncated gentle plans (two W+V+M "zeros" are 32/32 at 320 steps); single-env replays must use the pool's integer seeding; the executor's "finished" flag flips when the last phase is queued, not when it ends.

## 4. Related work

Conclusion first: the three ingredients (wrench feasibility, motion constraints, contact modes) each exist in the literature; what does not exist is their use to *redistribute* a dexterous demonstration's contacts onto a gripper plus its environment with a measured information-gain test. The closest threats are marked.

| paper | year | setting | representation | demonstrations | overlap with us | limitation for our question | source |
|---|---|---|---|---|---|---|---|
| Chavan-Dafle et al., Extrinsic dexterity: in-hand manipulation with external forces | 2014 | simple gripper + gravity / external contacts | regrasp primitives | no | names the capability we borrow | hand-designed primitives, no demonstration | [ICRA 2014](https://personalrobotics.cs.washington.edu/publications/chavandafle2014extrinsic.pdf) |
| Qin et al., DexMV | 2021 | human video → dexterous hand | hand + object pose | yes | video→robot pipeline | kinematic translation, same morphology class | [arXiv 2108.05877](https://arxiv.org/abs/2108.05877) |
| Cheng et al., CMGMP: contact-mode guided motion planning | 2021 | quasi-static dexterous manipulation | discrete contact modes + continuous state | no | the mode sequencing we lack | no demonstration, model complexity | [arXiv 2105.14431](https://arxiv.org/abs/2105.14431) |
| Zhou & Held, Learning to grasp the ungraspable with emergent extrinsic dexterity | 2022 | gripper + wall / table | implicit (RL policy) | no | gripper borrows the environment | contact structure not explicit, training-heavy | [arXiv 2211.01500](https://arxiv.org/abs/2211.01500) |
| Hegeler et al., Teaching contact-rich tasks by constraint extraction | 2023 | visual demo → contact-rich task | contact modes + fitted holonomic constraints | yes | closest to our V / M extraction | no wrench transfer, no embodiment change | [arXiv 2303.17481](https://arxiv.org/abs/2303.17481) |
| Explicit contact optimization (whole-body) | 2024 | contact-rich manipulation | continuous surface contact representation | no | alternative to our discrete atlas | not a gripper + environment setting | [arXiv 2408.15726](https://arxiv.org/abs/2408.15726) |
| Physics-driven data generation for cross-embodiment contact-rich policies | 2025 | human demo → robot data | physics-refined retargeted trajectories | yes | demo + physics refinement | data generation, no necessary-constraint test | [arXiv 2502.20382](https://arxiv.org/abs/2502.20382) |
| DexNoMa / GD2P, geometry-aware non-prehensile pushing and pulling with dexterous hands | 2025–26 | dexterous hand pushing 2.3k objects (sim) | hand poses for pushing | synthetic | a possible teacher source | dexterous hand, not a gripper | [arXiv 2509.18455](https://arxiv.org/abs/2509.18455) |
| **Li & Brock, From a single demonstration to a general policy for contact-rich manipulation** | 2026 | one demo → multi-step contact-rich tasks | environmental-constraint primitives + transitions | yes | **constraint abstraction of one demo (threat)** | same embodiment; no wrench feasibility across effectors | [arXiv 2605.17601](https://arxiv.org/abs/2605.17601) |
| Zhang et al., SCSP: simultaneous contact selection and planning | 2026 | contact-rich manipulation | discrete/continuous contact locations | no | joint contact-location + trajectory optimisation (our atlas + top-8 is cruder) | no demonstration | [arXiv 2605.27972](https://arxiv.org/abs/2605.27972) |
| Zhu et al., CHORD: contact wrench guidance from human demonstration | 2026 | bimanual dexterous RL | wrench the hand can apply vs the human's | yes | wrench as the transfer quantity (threat) | hand-to-hand, RL | [arXiv 2607.00033](https://arxiv.org/abs/2607.00033) |
| C2Dex: contact-consistent reconstruction and retargeting from monocular video | 2026 | video → dexterous hand | object-side contacts in canonical space | yes | object-centric contacts | hand-to-hand | [arXiv 2608.07045](https://arxiv.org/abs/2608.07045) |
| **Contact-anchored retargeting and residual policy learning** | 2026 | human mocap → four robot hands | object-side contact structure + recovered forces | yes | **contact structure transfers across morphologies (threat)** | hand-to-hand, no environment redistribution | [arXiv 2609.24093](https://arxiv.org/abs/2609.24093) |
| One-shot transfer of long-horizon extrinsic manipulation through contact retargeting (Stanford) | 2024–25 | gripper, long-horizon extrinsic manipulation | contact constraints as distance cones, hand-designed pivot primitive | one demo | gripper + environment from one demonstration (threat) | primitives are hand-designed | [project page](https://tml.stanford.edu/extrinsic-manipulation/) |

Inference: none of these measures *whether the demonstration adds information beyond the task description* for a different embodiment with a controlled budget; that test, with its negative cases (airborne teacher, light object, wide feasible set), is where our contribution lies.

## 5. Alternative methods

Conclusion first: the planner, not the representation, is the weak part. Five credible options, ordered by expected value for the research question.

| option | what changes | implementation cost | expected value | risk |
|---|---|---|---|---|
| **A. Contact-mode sequence search** (CMGMP-style): nodes = active/passive contacts with stick/slide/off; edges checked by the LP and reachability; beam / A* over sequences; CEM only inside an edge | replaces the fixed phase count | medium (2–3 weeks): mode graph, LP on edges, executor hooks | high: directly targets 180°, cylinder, multi-phase; makes M searchable | combinatorial growth; needs good edge feasibility tests |
| **B. Robust LP ranking**: per candidate, 16–32 perturbation samples (±2–5 mm, normal, μ, mass, CoM); rank by feasibility probability and worst-case margin | changes the prior | low (3–5 days) | **tested (E1): negative** with a footprint-inside-face proxy — the LP has no model of the loading phase in which the press fails | the physically best press is at the edge; a static proxy pushes away from it |
| **C. Contact-implicit / cascaded trajectory optimisation** (MPCC, SCSP) for the inner loop | replaces CEM refinement | high (4–6 weeks) | medium: smoother plans, natural mode switches | numerical difficulty in 3D; solver dependence remains |
| **D. Force-controlled loading** (track a commanded edge force while the object rotates; residual policy later) under the planner | execution layer | **implemented (opt-in, `BDEX_PRESS_FORCE`)** | **measured: perturbed success 0.32 → 0.46 at 15 N on two plans**; softer PD gains alone kill the press | needs re-planning under regulation and more plans before a claim |
| **E. Policy distillation conditioned on (W, V, M)** from robustness-gated rollouts | adds learning | medium-high | only after A/B: the data generator must be robust first | premature; dilutes the planning claim |

## 6. Recommended direction

Primary strategy: **keep (W, V, M) as the interface and the LP as the cheap proposal; replace the fixed-K CEM by a contact-mode sequence search (A); keep CEM as the within-edge refinement; add the compliant execution layer (D) before any hardware and treat press robustness as an execution problem, not a ranking problem (E1 was negative).** Rationale: the measured failures (180°, two tumbles, cylinder, V+M on the turn) are mode-sequencing failures and the 2 mm press window is an execution failure; A and D attack them with the smallest new machinery and keep the information-gain test intact. Do not pursue B (static robust ranking), C or E in the next cycle.

Secondary: broaden teachers. Checked tonight: OakInk2 (2 841 labelled segments) has non-prehensile verbs only for articulated objects (drawer pushes, cap flips); DexCanvas has 3 table-top reorientations in 2 130 trajectories; EgoDex has no object poses; HOT3D needs a registration by the user. Human table-top non-prehensile demonstrations are essentially absent from public data, so the practical options are recording a small set of our own pushing / pivoting demonstrations, or a synthetic dexterous pushing source (DexNoMa / GD2P) as the teacher.

## 7. Decisive experiments

| experiment | baselines / controls | metric | expected if the hypothesis holds | go / no-go |
|---|---|---|---|---|
| E1 Robust prior (B) vs nominal prior, tumble, 10 seeds — **done, no-go** | nominal top-8; goal-only | held-out success; perturbation pass rate (5 conditions) | robust prior keeps ≥ 4/5 perturbation conditions on its best plan and raises held-out from 0.14 | measured: 0.09 vs 0.18, worse on 8/10 seeds → the flat-pad press is the limit; a wider pad / compliant controller (D) comes first |
| E2 Mode-sequence search (A) on 180° turn and cylinder, equal rollout budget | fixed-K CEM (K = 3, 4); goal-only | held-out success; rollouts to first success; number of modes used | A solves 180° in ≥ 3/5 seeds with ≤ 768 rollouts; cylinder ≥ 1/3 | go if 180° ≥ 3/5; no-go on the cylinder means the LP needs end-face candidates |
| E3 H2 with ten more turn seeds at 320 steps — **done** | task W+V+M; goal-only; mirrored | paired held-out, Fisher on seeds | demonstration ≥ goal-only, ≫ task | measured: demonstration 0.83 = goal-only 0.88 (p = 0.50), > task 0.38 (8/10, p = 0.055) → H2 vs the task description only; no claim vs the goal |
| E4 Second teacher: DexCanvas 9610 on the tumble — **done (20 seeds)**; HOT3D / OakInk2 turn teacher — open | DexCanvas 9611 / 9625 | same as E3 | same ordering with a different demonstration | measured: 9610 0.145 vs task 0.055, better on 12/16 (p = 0.038); 9610 ≈ 9611 (p = 0.5) → the tumble H2 result is not teacher-specific |
| E5 Tool-mediated tumble with a tool-aware press (tip offset, lead) | jaw press | held-out success | ≥ 1/3 seeds with a grasped tool | otherwise drop tool tumbles from the claim and keep tool turns |
| E6 Extrinsic pivot (5 mm stop) — **done (15 seeds × 2 variants)** | task W+V+M; goal-only; with and without a fixture requirement in M | held-out; plans that use the stop | demonstration selects the stop push more often and scores higher than task | measured: 29/30 vs 18/30 runs push into the stop, 0.71–0.72 vs 0.21, paired 25/2 (p = 6 × 10⁻⁶); goal-only 0.59, not significantly below the demonstration (10/5) → H2 vs the task description holds with a fixture; no claim vs the goal |

Statistics: Wilson intervals on held-out rates; Fisher exact on seeds-with-a-success; paired sign test across seeds; report both horizons and both solvers.

## 8. Action plan

1. (now) Finish the running sweeps (two-tumble multi-phase, regulated planning, debounced tools); render and log. Next on the stop scene: the bar and the light cube against the stop, a second tumble demonstration (9610), and a two-tumble chain whose second tumble uses the stop.
2. (week 1) D: force-controlled loading for the press (commanded contact force at the edge, force-rate limit) and a wider pad variant; re-run the perturbation table — E1 showed the ranking cannot buy this and the stiffness diagnostic showed softer gains cannot either.
3. (weeks 2–4) A: contact-mode graph (stick / slide / off per contact, LP on edges), beam search with a rollout budget, CEM inside edges; E2 on 180° and the cylinder.
4. (week 2, parallel) Teacher data: record 10–20 own table-top pushing / pivoting demonstrations (hand + object tracking), or import DexNoMa synthetic pushes; OakInk2 and DexCanvas do not contain them (checked).
5. (after D) residual policy on top of the compliant layer only if the perturbation table improves.
6. Do **not** build yet: RL / PPO or distillation (E), contact-implicit TO (C), new objects beyond cube / bar / cuboid / cylinder, hardware.

## Final quality check

1. Verdict stated first with the largest threat and the main risk — yes (§1).
2. One falsifiable hypothesis separated from the vision — yes (§2).
3. Measured results, failures and uncertainties separated; planning success never equated with held-out — yes (§3.3).
4. Every cited paper has a title, year and link — yes (§4); claims from the reference review that could not be verified were left out.
5. Every recommendation has a reason and a measurable criterion — yes (§6–§7).
