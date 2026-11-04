# Phase 2.10b method

Updated 2026-11-04 14:50 CET (design as implemented; the frozen controller is recorded in `FROZEN_210B.json` when it exists). Simulation only (ManiSkill 3, CPU PhysX, xArm7 with a parallel-jaw gripper holding a rigid object as the tool).

## Components and their inputs / outputs

| Component | Inputs | Outputs | Used for | Code |
|---|---|---|---|---|
| World model (WM) | object pose and twist, tool (TCP) pose and twist, a 7-D control sequence (10 Hz), object and tool surface points, at most one fixture box | stepwise future object pose/twist, contact and force proxies, 7-member ensemble spread | free-running rollouts of each scored proposal | `models/wm28.py` (Phase 2.8 architecture), checkpoints `results/oplay210/wm/c5w` (2.10), `results/oplay210b/wm/*` |
| Outcome model (OM) | pre-contact pose, contact primitive parameters (contact point, approach, push direction/length, ...), nearest fixture box | whole-primitive end rotation and COM displacement, probability of motion, force; 5 members | cheap evaluation of many proposals (25 % of the score; M2/M3 successor prediction) | `models/pom28.py`, `results/oplay28c/pom/p` |
| Contact-effect atlas (H1) | source play events: canonical contact geometry (12 numbers, no identities), realised contact-mode transition, effect, provenance | p(mode | contact geometry), blended with B's own outcomes; per-mode realisation rate of B | B play proposal selection (arms E, F) | `bench210b/atlas210b.py`, `scripts/v210b/build_atlas210b.py` |
| Reachability V (H2) | current object pose and shape descriptors, masked goal (rotation still needed, support-face change, planar distance), object and held-tool extents, fixture geometry relative to object and goal, table position | P(reach the goal within 1 / 2 / 4 primitives), ensemble std | play goal selection (arm G), MPC pre-ranking of a 256-proposal pool (M3, M5), terminal value (M4, M5) | `bench210b/value210b.py`, `scripts/v210b/{build_vdata,train_v}210b.py` |
| Proposal generator | measured state, goal, object/tool geometry, fixture | contact primitives (rotation-following arcs, twist-ranked pushes, rising pushes, memory/retry, optional fixture affordances) | candidate actions | `play/generic_primitives.py`, `planning/mpc29.py`, `planning/mpc210.py` |
| MPC | observation, masked goal, WM, OM, proposals, optional V | the chosen primitive, executed closed loop (waypoints re-targeted every 2 ticks) until done / stalled / goal; then replan | all three task families | `planning/mpc210.py`; trial runner `bench210/eval210.py` via `bench210b/eval210b.py` |
| Simulator oracle | simulator state | true outcomes of proposals | diagnostics only (privileged, never deployable) | – |

Score of a proposal (unchanged from Phase 2.10): 0.25 z(OM risk-averse masked error) + 0.75 z(WM rollout reach-and-hold cost, risk-averse over members) + 0.3 z(time); M4/M5 add 0.5 z(-V of each WM member's end state, mean - 0.5 std). Masked error: rotation (deg) + 1000 deg/m x planar COM distance (3 cm counts as 30 deg) for the scored parts.

## Benchmark protocol (2.10b)

Random stable goals (`bench210b/goals210b.py`): stable resting poses from the Phase 2.8 per-object table, screened (settle check, support margin >= 8 mm, no fragile upright pose of an elongated object: height >= 0.9 x longest extent and height / narrow footprint side >= 1.8), random yaw; orientation goals >= 60 deg geodesic from the start, alternating strata turn-about-vertical / support-face change; position goals 6-10 / 10-14 / 14-18 cm; goal congruent with the start (hull chamfer < max(4 mm, 5 % size)) redrawn; fixture clearance by polygon gaps (goal footprint >= 2 cm + 10 % extent, 3 cm success disc >= 2 cm, start-to-goal sweep never cut, its second half >= 2 cm). Success: 30 deg / 3 cm in the scored parts, supported and at rest (2 cm/s, 0.3 rad/s) for 3 consecutive control ticks after the first robot contact; the episode stops at once; cap 600 ticks. Safety: force reflex at 45 N (median of 3 ticks), stop at 80 N. Validity is decided once per trial without a controller (`scripts/v210b/validity210b.py`).

## H1: transfer-guided play for a new held tool B

Arms (equal simulated-tick budgets including counterfactual branches; identical scenes per seed): A uniform, B ensemble disagreement, C disagreement + effect/transition novelty, D Phase 2.10 cross-tool library (per-object body-frame contacts, effect-bin kernel; unchanged), **E geometry-aware atlas transfer** (per target mode tip/pivot/fixture/slide, the 2 of 150 sampled contacts with the highest p(mode | geometry) x B's realisation rate x rarity are instantiated with B's geometry and placed first in the pool; labelled set 2 random + 2 disagreement + 2 transfer score + novelty; B's realised modes update its local atlas and realisation rates), F = E with permuted atlas labels (control), G = E + V-guided goal selection (H2-play-on), H = E + distance-heuristic goal selection (H2-play-geometry). Adaptation: c5w fine-tuned 600 steps (lr 2e-4) on base replay (Phase 2.8 round a) + the arm's B data at a budget (5k = first 1k ticks per dataset of 5 objects x 2 tools, 25k = 5k each); controls r0 (base only) and raw c5w. Measured: WM error on a fixed uniform validation panel of B play on 3 other objects (10/30/60 ticks, by realised motion class), downstream SR on `MANIFEST_210B_bpanel.json` (B tools on training objects, 96 trials) with the same planner.

## H2: reachability from goal-free play

Hindsight relabelling of play chains: from the state at decision d, every settled branch end at decisions d..d+h-1 is reached within h primitives; per state up to 4 achieved goals and 4 distractors (random stable pose and/or 6-18 cm move) with random masks; labels by the 30 deg / 3 cm tolerance. 5-member MLP ensemble (31 inputs, 256-256). Held-out objects: pudding box, fish toothbrush holder, wood block, plant container. MPC uses (M2/M3) a 256-proposal cheap pool ordered by the OM successor's masked error (M2) or V(successor) - 0.5 std (M3), expected over the OM's motion probability; 80 % of the walk order by score, 20 % random; the inverse-kinematics walk keeps the first 24 feasible. M4 adds the terminal V term; M5 both.

## What is not implemented

Explicit multi-stage effect-graph search (M6) and learned action-conditioned Q; the terminal V term (M4) is the only multi-stage valuation. Real-robot perception.
