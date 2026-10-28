# Contact-role transfer: physics-valid hand demonstrations, simpler students

*Stage report, branch `contact-redistribution`, started 2026-10-27 22:45. Code `src/bdex/crt`, `scripts/crt`. Every number on this page is a measured simulation result unless marked as inference.*

## 1. Executive verdict

@include[docs/crt/verdict.md]

@include[docs/crt/status.md]

## 2. Research question

Conclusion: the stage tests whether a dexterous demonstration helps a simpler robot when the teacher's contacts cannot be copied — not as a trajectory to track, but as a source of contact roles and intermediate goals.

Two problems are separated:

- **Contact-role allocation:** which surface — robot, tool, table or fixture — supplies each contact the task needs (who drives, what pivots, what supports, what guides).
- **Contact-transition planning:** in which order contacts are made, released and replaced so the object stays feasible while progressing to the goal.

**Falsifiable hypothesis (H1).** With the goal always given and dominating the cost, adding the teacher's contact-role sequence or resting subgoals raises held-out success (goal reached without a sustained force above the limit), or lowers the CEM rollouts needed for the first search success, on tasks whose goal admits several contact strategies — and the teacher's full object trajectory does *not* help where the student cannot move the object the way the hand did (the in-air box turn). H1 is rejected if, on every task, the paired run-level bootstrap interval of (teacher arm − goal only) success on the matched (student, seed) cells contains 0 or lies below it for every teacher-informed arm.

**Broader vision (not tested here).** Translate demonstrations of real human hands into strategies for robots with different contacts. The teachers here are oracle demonstrations in simulation; real human data enters only through the finger postures.

## 3. Current evidence

### 3.1 Benchmark: six task scenes, one object each

Conclusion: every task forces the student to give at least one of the hand's contact roles to the environment or to a tool — the box is wider than the jaw's usable opening, the tile is half inside a slot, the plate is too thin to pick up, the ball is three times wider than the jaw.

| task | object (simulated) | what has to happen | interactions the student needs | priority |
|---|---|---|---|---|
| A1 box tip | box 13 × 9.5 × 8.5 cm, 0.30 kg, μ 0.5 (every side wider than the planner's usable jaw opening of 8.0 cm; the 8.5 cm side is just under the jaw's measured 8.9 cm maximum, so "ungraspable" is a planner margin there, not geometry) | tipped 90° onto its far face | table support, a fixture or tool as pivot, pushing | highest |
| A2 box flip | same | turned upside down (180°) | two tips, staged support | highest |
| A3 box turn in the air | same | goal of A1; the teacher lifts and turns the box in the air | the student cannot lift it: same goal, different path | highest |
| B tile slot | tile 10 × 7 × 2.4 cm, 0.10 kg, 3 cm sticking out of a 3.2 cm slot | pulled out, turned over, pushed into a second slot | slot-edge contact, drag, pivots, repositioning | highest |
| C plate flip | plate 20 × 15 × 0.8 cm, 0.30 kg, on a 6 cm platform | turned upside down | slide to the edge, edge grasp or tool, pivot | |
| E bar insertion | bar 22 × 2.8 × 2.8 cm, 0.12 kg, lying on the table | stood upright inside a 4.4 cm square receptacle with a 7 cm rim | reorientation by 90°, lift over the rim, placement | |
| F ball stairs | ball 28 cm, 0.55 kg, μ 0.5, rolling resistance | pushed up two 5 cm steps onto a 42 cm deep landing | pivots over step edges, guiding | |

D (obstructed ring or handle) is not built.

![](results/crt/fig/scene_box_tip.png)

![](results/crt/fig/scene_tile_slot.png)

![](results/crt/fig/scene_plate_flip.png)

![](results/crt/fig/scene_bar_insert.png)

![](results/crt/fig/scene_ball_stairs.png)

### 3.2 Teacher demonstrations: a MANO hand as a physics body

Conclusion: the teachers are physically valid — the object moves only through simulated contact with a force-limited hand — and human-like in two measurable ways (finger shapes are DexCanvas frames, wrist motion is min-jerk); they are scripted, not recorded.

- **Hand.** The DexCanvas MANO hand (hand_shape_01) with its six virtual root joints removed: the palm is pulled to its target by a 6-DoF spring, the 22 finger joints by force-limited drives (≈ 10 N at a fingertip). SAPIEN does not enforce the spring's force limit, so the target is clamped every physics step to within 25 N and 2.5 N m of the current palm pose. Hand links ignore gravity (the arm carries the hand) and do not collide with each other. Skin friction 1.2 (combined with the object's by PhysX averaging).
- **Programs.** Each task has a rule-based contact-mode program: reach (pre-shaped, wide aperture), close (onto the grasp, then past contact), act (the object is driven along a planned motion — tip about its support edge, slide, carry, climb — while the hand keeps its pose relative to the object), release, wait. Hand placement is a constrained least-squares fit of fingertips and palm to targets on the object's current bounding box.
- **Finger postures** are medoid DexCanvas frames per contact pattern (open, press, pinch, tripod, span; 7 793 / 74 / 2 737 / 1 954 / 2 969 frames from five box-object shards). Two are derived and marked as such: *flat* (the open hand with the thumb in the palm plane) and *point2* (index and middle straight, ring and little finger curled).
- **Trajectory optimisation.** CEM over each program's continuous parameters (grip offset, press depth, flexion, timing, release angle) on noisy starts; the result is re-tested on 8 more noisy starts.

@include[docs/crt/results_teachers.md]

**How human-like are they?** Measured against 100 DexCanvas human trajectories on box-like objects (scripts/crt/humanlike.py): the fingers are — flexion range and peak finger speed lie inside the human 10th–90th percentile band — but the wrist is not: the teachers' wrist moves at about half the human peak speed (0.44 m/s, capped by the hand's force limit, vs 0.86 m/s) and, because every phase starts and ends at rest, its path is less smooth than a human's (velocity-based log dimensionless jerk −14.3 to −16.1 vs a human median of −12.8, 10th percentile −13.9). *An earlier version of this table used T⁵ instead of T³ in the jerk metric, which is not dimensionless and penalised the teachers' longer movements (−17 to −20 vs −14); the corrected gap is about half as large.* The experiment uses these teachers unchanged; faster, blended phases are in the action plan.

@include[docs/crt/results_humanlike.md]

### 3.3 Contact state and the student pipeline

Conclusion: the pipeline is four stages — transition search, role allocation, transition check, refinement — and the teacher is an optional prior on the first and a soft term in the last; the goal is always required.

@include[docs/crt/pipeline_svg.md]

| problem with the previous stage (GCT) | change in this stage | where it is measured |
|---|---|---|
| 1. The student tracked the teacher's object trajectory, which a different embodiment may not be able to follow | the goal is required and dominates the cost; the trajectory is an optional soft term (J_ref) and one extra candidate; roles-only and subgoals-only arms | 3.6 (arms), A3 (in-air teacher) |
| 2. Contact modes were coarse (none / push / grasp + a support flag) | M_t = (contact set, stick / slide / roll, support / drive / pivot / guide) for every touching body, the same for teacher and student | role labels in every clip; role similarity in 3.6 |
| 3. Instantaneous LP feasibility is not whole-motion feasibility | every mode switch is run alone in physics from its resting start (short rollout) before the full CEM; failed contacts are replaced | 3.7 |
| The pipeline had grown (probe, hybrids, strict cost, per-teacher projections) | four stages: transition search, role allocation, transition check, refinement | 3.3 |

- **Contact state M_t = (C_t, S_t, A_t).** C_t: one contact per touching body (finger link, palm, robot, tool, table, each fixture). S_t: stick, slide or roll from the relative velocity at the contact. A_t: drive (a moving body pushing the object or carrying it along while sticking), pivot (the object rotates about a sticking contact), support (carries ≥ 25 % of the weight), guide (anything else, e.g. a wall the object slides along). Computed identically for the teacher and the student. *SAPIEN reports contact normal impulses only (verified: a box held by friction against a 3 N push shows no friction force), so the forces drawn and used are normal forces.*
- **Cost.** J = J_goal + J_risk (+ 0.5 J_contact + 0.3 J_ref in the teacher arms). J_goal = goal error (orientation / 15°, distance outside the goal region / 3 cm) + 3 if the measured final state misses the goal. J_contact = 3 (1 − similarity of the student's and the teacher's contact-episode sequences). J_ref = DTW pose error to the teacher's object path. Goal success always comes from the measured final object state.
- **Budget.** Equal per arm: ≤ 4 candidate sequences, transition checks for ≤ 3 contacts per action, CEM 16 × 5 rollouts, 5 × 3 for robust selection, then 12 held-out starts (±1 cm, ±5°). The trajectory and all arms also get the teacher's object path as one more candidate sequence, so they can have a plan where the other arms have none; the arm tables therefore compare arms on matched (student, seed) cells and list runs without a plan separately.
- **Success.** A held-out rollout succeeds when the measured final state is in the goal region, the object did not explode or fall, and no contact force stayed above the limit (robot 80 N or fixture 160 N, averaged over 4 control steps). Goal reached with any force is reported beside it.

### 3.4 Results: oversized box (A1–A3)

@include[docs/crt/results_box_text.md]

#### A1 box tip

@include[docs/crt/results_box_tip.md]

@include[docs/crt/videos_box_tip.md]

#### A2 box flip

@include[docs/crt/results_box_flip.md]

@include[docs/crt/videos_box_flip.md]

#### A3 box turned in the air by the teacher

@include[docs/crt/results_box_turn_air.md]

@include[docs/crt/videos_box_turn_air.md]

### 3.5 Results: tile, plate, ball (B, C, F)

@include[docs/crt/results_bcf_text.md]

#### B tile slot

@include[docs/crt/results_tile_slot.md]

@include[docs/crt/videos_tile_slot.md]

#### C plate flip

@include[docs/crt/results_plate_flip.md]

@include[docs/crt/videos_plate_flip.md]

#### E bar insertion

@include[docs/crt/results_bar_insert.md]

@include[docs/crt/videos_bar_insert.md]

#### F ball stairs

@include[docs/crt/results_ball_stairs.md]

@include[docs/crt/videos_ball_stairs.md]

### 3.6 Does the teacher help? (information arms)

@include[docs/crt/results_arms_text.md]

![](results/crt/fig/arms.png)

@include[docs/crt/results_arms.md]

### 3.7 Transition validation: how often an LP-feasible step works in physics

@include[docs/crt/results_validation_text.md]

@include[docs/crt/results_validation.md]

### 3.8 Failures and caveats

@include[docs/crt/caveats.md]

## 4. Related work

Conclusion: contact-mode planning, extrinsic dexterity and single-demonstration transfer of environmental constraints exist; what is tested here — a physics-valid dexterous teacher whose contact roles are reassigned to a gripper, tools and fixtures under a goal-dominant cost, with a measured comparison of what each kind of teacher information adds — is not in the papers below. The closest threats are marked.

| paper | year | setting | representation | demonstrations | overlap with this stage | limitation for our question | source |
|---|---|---|---|---|---|---|---|
| Chavan-Dafle et al., Extrinsic dexterity: in-hand manipulation with external forces | 2014 | simple gripper + external contacts | regrasp primitives | no | the capability the students borrow from fixtures | hand-designed primitives, no demonstration | [ICRA 2014](https://personalrobotics.cs.washington.edu/publications/chavandafle2014extrinsic.pdf) |
| **Cheng et al., CMGMP: contact-mode guided motion planning** | 2021 | quasi-static dexterous manipulation | contact modes + continuous state | no | **stages 1–2 (threat on the planner)** | no demonstration | [arXiv 2105.14431](https://arxiv.org/abs/2105.14431) |
| Zhou & Held, Learning to grasp the ungraspable with emergent extrinsic dexterity | 2022 | gripper + wall, a box too wide to grasp | implicit (RL policy) | no | **task A: oversized box with a wall** | contact structure implicit, per-task training | [arXiv 2211.01500](https://arxiv.org/abs/2211.01500) |
| Hegeler et al., Teaching contact-rich tasks by constraint extraction | 2023 | visual demonstration → contact-rich task | contact modes + fitted constraints | yes | the contact-state abstraction | no embodiment change | [arXiv 2303.17481](https://arxiv.org/abs/2303.17481) |
| One-shot transfer of long-horizon extrinsic manipulation through contact retargeting (Stanford) | 2024–25 | gripper, extrinsic manipulation | contact constraints, hand-designed pivot primitive | one demo | **gripper + environment from one demonstration (threat)** | primitives hand-designed | [project page](https://tml.stanford.edu/extrinsic-manipulation/) |
| Physics-driven data generation for cross-embodiment contact-rich policies | 2025 | human demo → robot data | physics-refined retargeted trajectories | yes | demonstration + physics refinement | data generation, no information test | [arXiv 2502.20382](https://arxiv.org/abs/2502.20382) |
| **Li & Brock, From a single demonstration to a general policy for contact-rich manipulation** | 2026 | one demo → multi-step contact-rich tasks | environmental-constraint primitives + transitions | yes | **contact transitions from one demonstration (threat)** | same embodiment | [arXiv 2605.17601](https://arxiv.org/abs/2605.17601) |
| Zhang et al., SCSP: simultaneous contact selection and planning | 2026 | contact-rich manipulation | discrete / continuous contact locations | no | stage 2 + 4 | no demonstration | [arXiv 2605.27972](https://arxiv.org/abs/2605.27972) |
| **Contact-anchored retargeting and residual policy learning** | 2026 | human mocap → four robot hands | object-side contacts + forces | yes | **object-side contact transfer across morphologies (threat)** | hand to hand, no environment or tools | [arXiv 2609.24093](https://arxiv.org/abs/2609.24093) |

Inference (author): the contribution that survives these papers is the *role reassignment* — the hand's drive and pivot roles handed to a jaw, a tool and fixtures by one planner — together with the measured comparison of trajectory, role and subgoal information under a goal-dominant cost. The planner stages themselves are close to CMGMP and SCSP and should be presented as engineering.

## 5. Alternative methods

@include[docs/crt/alternatives.md]

## 6. Recommended direction

@include[docs/crt/recommendation.md]

## 7. Decisive experiments

@include[docs/crt/experiments.md]

## 8. Action plan

@include[docs/crt/action.md]

## Final quality check

@include[docs/crt/quality.md]
