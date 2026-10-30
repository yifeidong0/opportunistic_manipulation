# Phase 2.2 plan — generic contact primitives, effect-indexed experience, higher closed-loop success (2026-10-30, branch `oct_30_cross_effector_wm_2_2`)

## Targets set by the user
Skill-MPC closed-loop success (goal error ≤ 30° held 3 ticks) ≥ 80 % on the in-domain effectors and ≥ 50 % zero-shot on the five
unseen effectors; play must explore contact primitives generically (no cube-task-specific families); the pipeline must stay generic
across objects and effectors; reuse previous effectors' experience to make play on a new effector more efficient.

## Diagnosis carried over from Phase 2.1 (measured)
1. The oracle selector (perfect prediction, 8 hand-designed proposals) reached only 30 % at 120 actions and 52 % at 200 actions:
   the proposal set and its execution, not only the model, cap success. Yaw-180 goals were never solved.
2. The learned model's picked proposal delivered the promised ≥ 3° gain in 39–63 % of decisions (oracle 92 %).
3. Hand-designed families (approach / press_drag / step_climb / env_push / sweep / twist / tangential / radial) carry task knowledge
   (edges, fixture direction, "expected outcome" templates); a new object or effector needs new hand design.

## Hypotheses
- **H1 (generic primitive space).** One parametrised *contact screw* primitive (object-surface point, approach tilt, effector face,
  post-contact linear + angular motion, press depth, optional second leg) covers pushes, presses, drags, pivots, sweeps and
  fixture pushes without naming them. Effects (rotation axis / angle / translation / fixture contact) are measured, never declared.
- **H2 (effect-space quality-diversity).** Exploring to fill *effect bins* (what happened to the object) with an online kNN effect
  predictor over primitive parameters yields more distinct object effects per tick than the Phase 2.1 family mixture
  (metric: effect bins filled, flips, yaw ≥ 45° events per 1000 ticks).
- **H3 (effect-indexed library for control).** Goal-directed retrieval of library entries (object-centric parameters, pooled over
  effectors, re-instantiated at the current pose) + world-model scoring beats the hand-template hybrid of Phase 2.1
  (same protocol, 120 and 200 actions). The empirical effect prior replaces the hand templates.
- **H4 (experience reuse for new effectors).** Seeding a new effector's play with the pooled library (transfer prior) reaches a given
  effect coverage in fewer ticks than independent play; a short calibration play (few-shot, 1500 ticks ≈ 2.5 min sim) on an unseen
  effector raises its success over zero-shot.

## Controls
Phase 2.1 best cells at 120 / 200 actions (hybrid-big 21/120, 19/60; oracle 36/120, 31/60); generic-oracle (ceiling of the new
proposal set); library-only selector (no model); random selector; zero-shot vs few-shot on the unseen effectors.

## Protocol (unchanged scene, starts, goals)
5 held-out starts × {yaw90, yaw180, flip90}, 120 and 200 actions; in-domain effectors sugar box, apple, large marker, fork;
unseen: gelatin box, racquetball, phillips screwdriver, tuna fish can, scissors. 30-trial cells for the final comparison.

## Schedule (8 h, from 10:10)
10:10 build generic generator + effect library + collector/MPC hooks + unit test · 11:15 play pass G1 (15 training effectors, 8000 ticks each)
· 11:45 generic-oracle / library / random cells · 12:30 pooled model (all Phase 2–2.1 data + G1) · 13:00 model / hybrid cells ·
13:30 iterate (G2 seeded with the G1 library, few-shot OOD passes, planner settings) · 15:30 final 30-trial and OOD cells ·
17:00 docs, page, commit · 17:45 end. Page refresh every 30 min; unfinished cells show "not run".

## Literature-informed additions (10:50, see RELATED_WORK_CROSS_EMBODIMENT.md)
- **H5 (skill-effect model).** A learned ensemble regressor from (primitive parameters, gravity in the object frame, effector shape) to the
  terminal effect (rotation, translation), success / fixture / face-change / unsafe-force probabilities generalises better than kNN
  retrieval to unseen parameters and effectors, and allows goal-directed *optimisation* of parameters (sampled θ scored by the model)
  instead of retrieval only. Control: kNN library prior (lib2 / hyb_bigft cells). Metric: success @200 in-domain and zero-shot.
- Deferred with reasons: particle-effector world model (8–16 h), per-effector latent few-shot adaptation (6–10 h), contact GNN.
