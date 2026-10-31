# Phase 2.8 method (draft, updated at freeze)

Written for a robotics PhD student who wants to reproduce or criticise the pipeline. Measured numbers live in RESULTS.md and RUN_LOG.md, not here.

## Pipeline in one paragraph

Goal-free play on 15 training objects and 8 held tools produces contact records. Short practice episodes with self-sampled goals label the planner's own proposals. A primitive outcome model (POM) learns whole-primitive rigid effects from object and tool geometry. At run time, MPC samples contact primitives, ranks them with POM, executes the best one closed-loop, measures the effect, remembers what worked in this episode, and plans again. No object name, tool name, goal class or fixture rule enters selection.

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
| Planner | `planning/mpc28.py` | Proposals, POM scoring by expected error, tabu for no-effect contacts, episodic memory, workspace-keeping cost |
| Robust control | `envs/cube_scene.py: robust_ik` | Failed IK steps retried at a fraction of their length; applied to every method |

## Decisions that are easy to misread

- **POM is a jumpy model.** One forward pass predicts the outcome of a whole primitive. No rollout, so no compounding error.
- **Expected error, not error of the mean.** A primitive either moves the object or leaves it, and the score mixes both outcomes.
- **Episodic memory is not task knowledge.** It stores the body-frame contact and measured rotation of primitives that gained at least 8 deg in the running episode, and forgets them when they stop working.
- **Sealed objects** enter only through `scripts/p28_eval.py`, with a configuration marked frozen, once.
