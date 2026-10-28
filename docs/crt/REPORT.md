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
- **Trajectory optimisation.** CEM over each program's continuous parameters (grip offset, press depth, flexion, timing, release angle) on noisy starts; the result is re-tested on 8 more noisy starts. The tile and bar programs (new in v2, after the v1 programs failed) are hand-tuned without CEM and measured on the same 8 starts.
- **New v2 teachers.** *Tile* (`slot_pinchroll`): two straight fingertips drag the tile out, a thumb–index pinch rolls it over in two in-hand quarter turns so the palm stays on top, the tile is set down and pushed into the second slot. *Bar* (`fulcrum_insert`): the fingertips lift one end so the bar pivots on its far end to upright (the table takes the pivot role), a pinch near the top carries it over the 7 cm rim and lowers it in. Both were found by six parallel strategy attempts (three per task); of the others, two more bar programs and one more tile program also worked (8/8 to 24/24 and 7/8 noisy starts), and one tile program worked only from the nominal start.

@include[docs/crt/results_teachers.md]

**How human-like are they?** Measured against 100 DexCanvas human trajectories on box-like objects (scripts/crt/humanlike.py): the fingers are — flexion range and peak finger speed lie inside the human 10th–90th percentile band (the tile teacher's flexion range, 1.02 rad, is above it) — but the wrist of the teachers used in v2 is not: it peaks at 0.42–0.45 m/s against a human median of 0.86 m/s, its median speed while moving is 0.06–0.15 m/s against 0.26 (the ball's 0.34 is the exception), and its path is less smooth (velocity-based log dimensionless jerk −14.3 to −19.0 against −12.8 [−13.9, −11.6]). *An earlier version used T⁵ instead of T³ in the jerk metric, which is not dimensionless; the corrected gap is about half as large.*

**A human-speed variant (measured, not used by v2).** The wrist speed cap was the hand model, not the programs: the palm spring's damping brakes any commanded motion at F_MAX / c ≈ 0.5 m/s (measured 0.43). An opt-in timing variant (`Runner(timing="fast")`, `make_teacher.py --timing fast`) adds a velocity feed-forward to the palm drive (spring and damping together still clamped to 25 N / 2.5 N m), plans each reach from its arc length at human peak speed through the stand-off pose instead of stopping there, and shortens the object-following, release and wait phases (per-program factors tuned on the nominal and 8 noisy starts). With the stored teacher parameters all seven teachers then lie inside the human band for peak (0.71–0.90 m/s) and median wrist speed (0.20–0.36 m/s), keep nominal success, and are as robust or more (plate 7/8 → 8/8; box tip 7/8 → 8/8, partly code drift since its recording; the ball 3/8 → 3/8); the jerk is inside the band for 4 of 7. Durations halve (box tip 8.6 → 4.0 s, tile 25.7 → 14.3 s). **It is not used by the v2 students:** the contact-state abstraction (3.3) is tuned to the slow teachers, and at human speed the role phases change for 6 of 7 tasks — the box-tip teacher loses its "hand drives + table pivot" phase — so the roles must be re-checked before a v3 uses these teachers. The default timing is bit-identical to before (checked on five tasks).

@include[docs/crt/results_humanlike.md]

*Current (v2) teachers and the human-speed variant side by side (a star marks values inside the DexCanvas 10th–90th percentile band):*

@include[docs/crt/results_humanlike_fast.md]

### 3.3 Contact state and the student pipeline

Conclusion: the pipeline is four stages — transition search, role allocation, transition check, refinement — and the teacher is an optional prior on the first and a soft term in the last; the goal is always required.

@include[docs/crt/pipeline_svg.md]

| problem with the previous stage (GCT) | change in this stage | where it is measured |
|---|---|---|
| 1. The student tracked the teacher's object trajectory, which a different embodiment may not be able to follow | the goal is required and dominates the cost; the trajectory is an optional soft term (J_ref) and a reserved candidate slot; roles-only and subgoals-only arms | 3.7 (arms), A3 (in-air teacher) |
| 2. Contact modes were coarse (none / push / grasp + a support flag) | M_t = (contact set, stick / slide / roll, support / drive / pivot / guide) for every touching body, the same for teacher and student | role labels in every clip; role similarity in 3.7 |
| 3. Instantaneous LP feasibility is not whole-motion feasibility | every mode switch is run alone in physics from its resting start (short rollout) before the full CEM; failed contacts are replaced | 3.9 |
| The pipeline had grown (probe, hybrids, strict cost, per-teacher projections) | four stages: transition search, role allocation, transition check, refinement | 3.3 |

**What changed in v2** (after the code review of v1 and the diagnosis of the cells without a plan; every v2 run uses all of it unless noted):

| stage | v1 | v2 | why |
|---|---|---|---|
| search: action variants | resting states de-duplicated by pose only, so a push and a grasp reaching the same state were merged and the grasp was dropped | every driving variant of a state is kept and expanded into the sequences | the jaw never got a grasp-driven pivot before a later action |
| search: leaning states | support from the 8 hull corners; a box leaning on a stop edge had no support polygon | support from dense surface samples within 1.5 mm of the table or any fixture surface | the stop-based box flip (tip over the stop, then over the table edge) was never planned |
| search: rests | the first contact after a tip was taken as a resting state | a landing is a rest only if the centre of mass lies inside the support with a margin; otherwise the object keeps rotating over the next edge (up to three pivots merged into one action, ≤ 182°) | the plate's 97° landing could not stay put |
| search: walls | a tip toward a flush wall was blocked after 4° and dropped | the box may tip with its top edge sliding down the wall (found by the no-plan diagnosis; only the 4 wall / corner cells change, their finished runs were re-run) | wall and corner students had no sequence |
| search: climb path | the ball's climb was resampled by picking the next sample (76 of 150 poses repeated) | interpolated (positions linear, rotations slerp) | the staircase twist made the stair contacts look sliding to the LP: no ball student had a plan (only ball cells change) |
| contact state | teacher and student used different velocity estimators; the student's robot was one net force at zero velocity | one estimator (the same window) on both sides; one contact per body — finger link, jaw side, robot link, tool, each fixture — with its measured body velocity; the student's own fixtures measured apart from the task's | role labels, role similarity and J_contact were not comparable (the box-tip teacher had no pivot phase) |
| teacher path (trajectory, all arms) | one more candidate that competed with the searched sequences and was silently dropped on some tasks | a reserved slot among the 4 candidates, screened first; whether it was kept is logged | the arm meant different things on different tasks |
| starts | noise could push the box into a stop 1 mm away | rejection-sampled until the object is ≥ 1 mm clear of every fixture; the same robust-selection and held-out starts for every arm of a student | physically invalid starts |
| success | goal reached and no explosion or fall; a sustained force above the limit only added a risk cost | also no sustained force above the limit (robot 80 N, fixture 160 N, 4-step mean); goal reached with any force reported beside it | 40 % of the v1 box-tip successes pressed > 80 N |
| measures | J_ref on a trimmed teacher vs an untrimmed student; rests without an angular-speed test; rollouts to the first success counted validation rollouts | both paths trimmed; rest = linear and angular speed below a threshold; CEM rollouts to the first search success, with runs without one counted | |
| reporting | each arm pooled over its own runs; Wilson intervals over held-out starts | matched (student, seed) cells, intention-to-treat beside them; two-stage cluster bootstrap (students, then seeds) and paired arm − goal differences | different denominators per arm; intervals ≈ 3× too narrow |

- **Contact state M_t = (C_t, S_t, A_t).** C_t: one contact per touching body (finger link, palm, robot, tool, table, each fixture). S_t: stick, slide or roll from the relative velocity at the contact. A_t: drive (a moving body pushing the object or carrying it along while sticking), pivot (the object rotates about a sticking contact), support (carries ≥ 25 % of the weight), guide (anything else, e.g. a wall the object slides along). Computed by the same code for the teacher and the student (v2; the remaining differences — sampling rate, per-finger vs per-jaw-side grouping — are in 3.11). *SAPIEN reports contact normal impulses only (verified: a box held by friction against a 3 N push shows no friction force), so the forces drawn and used are normal forces.*
- **Cost.** J = J_goal + J_risk (+ 0.5 J_contact + 0.3 J_ref in the teacher arms). J_goal = goal error (orientation / 15°, distance outside the goal region / 3 cm) + 3 if the rollout is not a success (goal missed, or a sustained force above the limit). J_contact = 3 (1 − similarity of the student's and the teacher's contact-episode sequences). J_ref = DTW pose error to the teacher's object path. Goal success always comes from the measured final object state.
- **Budget.** Equal per arm: ≤ 4 candidate sequences, transition checks for ≤ 3 contacts per action, CEM 16 × 5 rollouts, 5 × 3 for robust selection, then 12 held-out starts (±1 cm, ±5°). In the trajectory and all arms the teacher's object path takes one of the 4 candidate slots when its contacts are feasible (screened first), so the budget is equal; arms can still differ in whether they have a plan (the ranking decides which 12 sequences are screened), so the arm tables compare arms on matched (student, seed) cells and list runs without a plan separately.
- **Success.** A held-out rollout succeeds when the measured final state is in the goal region, the object did not explode or fall, and no contact force stayed above the limit (robot 80 N or fixture 160 N, averaged over 4 control steps). Goal reached with any force is reported beside it.

### 3.4 What the students do: rollout gallery and one teacher → many students

@include[docs/crt/gallery_text.md]

@video[results/crt/media/transfer_reel.mp4](One teacher, many students, every task in turn (title card per task). Top left: the MANO teacher with one force arrow per finger, palm, table and fixture, coloured by role, and its role timeline. Every other cell: one student's best run (nominal start); bar green = success without a force flag, red = failure with its measured cause; under each panel the student's role timeline and which surface holds the teacher's current role.)

@video[results/crt/media/gallery_0.mp4](Rollout gallery 1 of 4: two successes, then one failure, in turn; diverse effectors (jaw push, jaw grasp, spatula, hook, rod) and environment constraints (open table, stop, staged stops, wall, corner, platform, slots, receptacle, stairs).)

@video[results/crt/media/gallery_1.mp4](Rollout gallery 2 of 4.)

@video[results/crt/media/gallery_2.mp4](Rollout gallery 3 of 4.)

@video[results/crt/media/gallery_3.mp4](Rollout gallery 4 of 4.)

### 3.5 Results: oversized box (A1–A3)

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

### 3.6 Results: tile, plate, bar, ball (B, C, E, F)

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

### 3.7 Does the teacher help? (information arms)

@include[docs/crt/results_arms_text.md]

![](results/crt/fig/arms.png)

@include[docs/crt/results_arms.md]

#### Teacher–student correspondence: who holds which role, when

@include[docs/crt/correspondence_text.md]

![](results/crt/fig/role_vs_success.png)

![](results/crt/fig/timeline_box_tip.png)

![](results/crt/fig/timeline_box_flip.png)

![](results/crt/fig/timeline_box_turn_air.png)

![](results/crt/fig/timeline_tile_slot.png)

![](results/crt/fig/timeline_plate_flip.png)

![](results/crt/fig/timeline_ball_stairs.png)

### 3.8 Why does the teacher not help? Hypotheses A, B, C

@include[docs/crt/hypotheses_text.md]

@include[docs/crt/results_hypotheses.md]

@include[docs/crt/results_hypC.md]

### 3.9 Pipeline ablation, robustness and transition validation

@include[docs/crt/ablation_text.md]

@include[docs/crt/results_ablation.md]

#### Transition validation: how often an LP-feasible step works in physics

@include[docs/crt/results_validation_text.md]

@include[docs/crt/results_validation.md]

### 3.10 Tool use across phases: a tool, a tool change, then the bare jaw

@include[docs/crt/toolchange_text.md]

### 3.11 Failures and caveats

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

@include[docs/crt/method_spec.md]
