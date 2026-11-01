# Phase 2.8 method (frozen 2026-11-01 06:12)

Written for a robotics PhD student who wants to reproduce or criticise the pipeline. Measured numbers live in RESULTS.md and RUN_LOG.md, not here.

## Pipeline in one paragraph

Goal-free play on 15 training objects and 8 held tools trains a tick-level geometry-conditioned world model (W28-S). Short practice episodes with self-sampled goals label the planner's own proposals and train a primitive outcome model (POM). At run time, MPC samples contact primitives, ranks them with both models, executes the best one closed-loop, measures the effect, remembers what worked in this episode, and plans again. No object name, tool name, goal class or fixture rule enters selection.

## Components

| Part | File | What it does |
|---|---|---|
| Frozen benchmark | `scripts/p28_make_split.py`, `scripts/p28_freeze.py`, `docs/cross_object_2_8/SPLIT.json` | Objects, starts and goals fixed from geometry and a settling test before any play |
| Contact primitive | `play/generic_primitives.py` | Approach, contact, leg; legacy straight legs and second legs |
| Rotation-following contact | `play/arc.py` | Tool follows the rigid arc of the contact point about a pivot chosen by hull feasibility: centre-of-mass projection, support points, close fixture points |
| Contact sampling | `play/arc.contacts` | Pushing and friction-drive contacts; tip contacts preferred when friction times height exceeds the distance from centre of mass to axis |
| Play | `play/collector.py`, `configs/phase28_play.yaml` | Goal-free, settled before each record, full start and end poses stored |
| Practice | `play/practice28.py` | Self-sampled starts and goals; every proposal simulated from the saved state; separate data source |
| Outcome model | `models/pom28.py` | Interaction-frame inputs: object points, tool points at contact, fixture pairs, primitive vector, swept-contact features. Outputs: moved probability, rigid motion given motion, arc follow probability, force |
| Rising push | `play/arc.rising_push` | Straight push on a trailing face in the upper part of the object, with a rising slope, along the direction a tilt needs. A fixture in that direction acts as the pivot with no special case |
| Planner | `planning/mpc28.py` | Proposals, combined scoring, tabu for no-effect contacts, episodic memory, workspace-keeping cost |
| World model | `models/wm28.py`, `models/train28.py` | W28-S, tick-level, point-set geometry, no contact tokens as inputs |
| Robust control | `envs/cube_scene.py: robust_ik` | Failed IK steps retried at a fraction of their length; applied to every method |

## Frozen configuration

`docs/cross_object_2_8/FROZEN.json`: 24 candidates per decision, 70 % rotation-following and rising contacts, the rest torque-aligned pushes, episodic memory on, no library candidates. Score: normalised average of the outcome model's expected error and W28-S's risk-averse rollout cost. Selected on training objects only.

The effect library from Phase 2.7 is not used at run time. On the dev suite its candidates were chosen most often and gained 1-7 deg per decision, so they were removed. It remains in the baselines.

## Decisions that are easy to misread

- **POM is a jumpy model.** One forward pass predicts the outcome of a whole primitive. No rollout, so no compounding error.
- **Expected error, not error of the mean.** A primitive either moves the object or leaves it, and the score mixes both outcomes.
- **Episodic memory is not task knowledge.** It stores the body-frame contact and measured rotation of primitives that gained at least 8 deg in the running episode, and forgets them when they stop working.
- **Handwritten geometry.** Rotation-following contacts, tip-feasible contact sampling and rising pushes are handwritten proposal generators driven by geometry and the required rotation. They hold no object, tool or goal class, but they are not learned. Ranking is learned.
- **Sealed objects** enter only through `scripts/p28_eval.py`, with a configuration marked frozen, once.
