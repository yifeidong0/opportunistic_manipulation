# Phase 2.15 results — environment-constraint tipping primitive and a from-scratch pipeline on the Phase 2.10b official benchmark

Updated 2026-11-07 07:09 CET. **Status: PARTIAL — play wave 1 and the H1 control running.** Built by `scripts/v215/page215.py` from `results/phase_2_15/summary_play.json`, `wm_err/ood.json`, `bench.json` (commit 2ebe28a, design sha 5d587999c814). Plan: `PLAN_215.md`; decisions: `DECISIONS_215.md`; failures: `FAILURES_215.md`; handoff: `HANDOFF_215.md`. Benchmark progress: no benchmark trial recorded yet.

## Verdict
_Written after every result of the phase is seen (pending)._

## What is being tested
**The primitive.** A held tool pushes the target object's side into a nearby fixture (a step or a wall) so that the constraint, not the tool, turns the object: the fixture blocks the object's far bottom edge, the push above the centre of mass produces a moment about that edge, and the push depth sets how far the object rotates. It is expressed in the generic contact-screw parameterisation of Phase 2.2 (`play/wedge215.py`): **wedge push** (object not yet against the fixture: a horizontal push on the face looking away from the fixture, in the upper half of the object, 4–16 cm past the constraint) and **wedge arc** (object against the fixture: a rotation-following contact about the fixture edge, 30–100°, sign chosen so that the centre of mass moves over the constrained edge). It is drawn only when a fixture is within 25 cm; it is one more family in the proposal mixture (play: 40 % of the pool when a fixture is in reach; planner: 30 % of the proposals when the goal needs a support-face change). Nothing branches on object, tool or fixture names.

**H1 (play):** with the wedge family, goal-free play produces more tool-induced settled face changes, in particular from flat rest states, than the same play without it (paired, same scenes). **H2 (benchmark):** a pipeline rebuilt from scratch — wedge-biased play → world model trained from scratch → reachability model V → planner with V pre-rank, hold, graph cache and the wedge quota — raises closed-loop success on the Phase 2.10b official matrix over the best previous controller (r1_m3h, 64.9 %), in particular on the support-face strata (30.7 % and 9.2 %). User target: 80 %.

**Design** (`DESIGN_215.json`, frozen 06:43 before any run): 60 play contexts = the 15 training tools × 4 training objects each (21 objects of the Phase 2.8 split v3), fixture families none / straight wall / low step / turned wall cycled (15 contexts each), 16,000 charged simulator ticks per context, 12 decisions per scene, K = 8 labelled branches per decision. Wave 1: G0cw (Phase 2.13 local continuation rule + wedge family, seed 1). Control for H1: G0c (same rule, no wedge family, seed 1) on the 45 fixture contexts. Wave 2: Gvw (Phase 2.14 state-value transfer from the wave-1 graphs + wedge family, seed 2). World model: Phase 2.8 architecture (`train28`), 6,000 steps from scratch on the GPU, no warm start; V: Phase 2.10b recipe on the same play; graph cache: wave-1 graphs. Outcome model: Phase 2.8c `pom/p`, reused and declared. Evaluation: the 1,080-trial official matrix (20 tools × 36 objects, fixture / no fixture, five goal strata), 600 actions, same validity rules as Phase 2.10b.

## Experiment 0 — smoke test of the primitive (one scene each, before the design was frozen)
| smoke scene (seed 97, 12 decisions, 1 scene) | arm | labelled branches | wedge branches | wedge tip onsets (≥ 25°) | settled face changes from flat by a wedge branch | peak tilt of wedge branches mean / max |
|---|---|---|---|---|---|---|
| pudding box, banana, low step | Uw | 84 | 11 | 7 | 1 | 40° / 92° |
| foam brick, sugar box, straight wall | Uw | 90 | 16 | 0 | 0 | 2° / 4° |
| Wrigley box, large marker, turned wall | Uw | 93 | 0 | — | — | — |

Reading: on a low step the family does what was asked (the step blocks the bottom edge, the push above the centre of mass turns the object to standing, deeper push = more rotation); against a wall of the object's own height there is no edge to pivot over, so pressing cannot tip it — walls remain the domain of the existing brace / pivot families; the turned-wall arc stage found no candidate under the strict contact filter (loosened afterwards to −0.3 on the face-normal test).

## Experiment 1 — the wedge family in goal-free play (H1; paired G0cw − G0c on the same scenes)
_Not available yet._

### By fixture family
_Not available yet._


## Experiment 2 — models trained from scratch on the 2.15 play
_Training summaries not available yet._

### Held-out world-model error (free-running, by what really happened)
_Not available yet._


## Experiment 3 — closed-loop success on the Phase 2.10b official benchmark (H2)
_Not available yet._


## Failures and limitations
See `FAILURES_215.md`. The wedge family needs a step-like edge: walls of the object's height block but do not tip it. The outcome model is the Phase 2.8c one (not retrained). One seed per wave; the H1 control covers the 45 fixture contexts of wave 1 only.

## Reproduction
`HANDOFF_215.md` lists one resume command per stage; every session, trial and model is rebuilt from files on disk. Records: `results/phase_2_15/play/<arm>/s<seed>/<ctx>/` (index, graph, rec, trace, dlog, ticks, states), `wm/w215`, `value/`, `mpc/<ctrl>/official_t600/<trial>.json`, `videos/`.
