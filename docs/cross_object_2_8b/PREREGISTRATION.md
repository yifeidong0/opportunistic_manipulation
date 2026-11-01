# Benchmark v2: pre-registered evaluation rules

Fixed on 2026-11-01 before any v2 play, tuning or evaluation. Changes after the first test result are not allowed. Additions are listed separately and labelled.

## Question

Can a world-model-first closed-loop planner, trained from play on 25 non-rolling objects with 8 held tools, reach at least 80 % success on those objects and at least 80 % on 10 untouched objects, with no rule that names an object, tool, goal class or fixture?

## Trials

| Item | Rule |
|---|---|
| Objects | `SPLIT_V2.json`: 25 training, 10 test, plus `dev_exposed` (evaluated in the first half of 2.8, used for model selection, never called unseen) |
| Tools | The 8 held tools of Phase 2.8. The tuna can stays as an effector; it is not a target |
| Goals | yaw 90, yaw 180, alternate stable pose, instances of a rotation goal, not planner classes |
| Starts | Index = 2 × tool index + start number (0 or 1), so each tool sees its own starts. Development uses start numbers 2 and up on training objects, or `dev_exposed` objects |
| Size | 25 × 8 × 2 × 3 = 1,200 in-domain trials, 10 × 8 × 2 × 3 = 480 test trials |
| Budget | 300 control ticks at 10 Hz |

## Scoring

| Item | Rule |
|---|---|
| Success | Geodesic orientation error at most 30 deg for 3 consecutive ticks, object touching table or fixture, after the first robot contact, within budget |
| Held | Success, and error still at most 30 deg 12 ticks later |
| No-contact success | Counted as failure and reported |
| Invalid start | Does not settle within 60 ticks, or drifts more than 15 mm or 8 deg before first contact. Counted separately, replaced by the next reserve start (index 16-25) of the same goal |
| Lost object | Leaves ±0.42 m or falls: failure |
| Force | Reflex at 45 N, sustained 80 N stops the trial as a failure |
| Reported beside the headline | Held rate, loss, high-force trials, Wilson 95 % intervals, per object, tool and goal, worst group |
| Symmetry | The headline metric ignores symmetry, as before. A symmetry-aware rate may be added beside it for objects with a measured symmetry; it never replaces the headline |

## Rules for the test set

- Test objects enter no play, normaliser, model selection, memory or teacher label.
- Model and planner are frozen from training-object and `dev_exposed` data only.
- The test is one-way. If either bar is missed the number stands; further work needs a new untouched set.
- A cell may be declared impossible only by a geometric or feasibility rule stated before seeing method results. Otherwise it stays a failure.

## Known limits, stated in advance

- Collision is the convex hull, so concave features do not exist in simulation.
- Mass is 300 kg/m³ times hull volume for all objects, which differs from real masses (wood block 0.25 kg against about 0.73 kg). A mass sensitivity test is planned.
- The simulator has no rolling resistance; rolling bodies are excluded instead of adding friction.
- Friction 0.6 is an estimate, not a measurement.
