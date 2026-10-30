# Phase 2.1 — making the cross-effector world model usable for control (branch `oct_30_cross_effector_wm_2_1`, started 2026-10-30 04:40)

Goal of Phase 2 restated: one shared contact-conditioned world model (WM) over many held tools, knowledge-guided play that makes the
*next* tool cheaper to learn, and goal-conditioned MPC that works with the learned model. Phase 2 delivered the shared model
(stable over 15 effectors) but (a) MPC success stayed at 1/60 and (b) the knowledge terms did not speed up exploration.

## Diagnosis from Phase 2 logs (measured, `results/oplay2`)
1. Held-out error by contact mode: in the `sliding` mode (robot pushing) the WM is **worse than persistence** (2.45° vs 1.61° at 5 steps);
   flip windows are ~1 % of windows and never evaluated separately; model and planner are never tested on the event that matters (a flip).
2. The planner scores the **member-mean rotation**: when members disagree about a flip the mean is a half-flip, and the min-over-horizon
   cost rewards it (optimism = model exploitation; disagreement 3.7° ↔ error 10.6°, so the ensemble knows when it is wrong).
3. Rollouts move the TCP **kinematically through the object** (no contact constraint): during a press / drag the predicted effector
   penetrates the cube, the features leave the training distribution and the contact tokens are derived from impossible geometry.
4. The MPC proposal families **do not include press-drag / step-assisted flips**; a 15-tick horizon re-planned every 2 ticks never
   completes a 20–30-tick primitive (play uses persistent intentions for exactly this reason).
5. Step-assisted flips are rare in play (17 of 107 flips in a sample; 8 % of ticks with step contact): no primitive aims at
   "push to the step and tip over it".
6. The transfer term rewards outcomes others achieved regardless of whether this tool can realise them (borrowed intentions time out).

## Hypotheses tested in 2.1 (each with a control)
H1 **Planner**: skill-level MPC (primitives executed as intentions to completion, evaluated over their full duration) + contact-constrained
   TCP + pessimistic (worst-members) scoring raises success over Phase 2 play-proposal MPC. Controls: template-only (geometric expected
   outcome, no WM), random primitive (no model, no template), oracle-simulator primitive selection (upper bound).
H2 **Model**: more transitions per effector (cheap play: 4 000 ticks ≈ 2–5 min) + larger / longer-unroll training raise flip recall and
   lower contact-mode error; measured on the same held-out windows against the Phase 2 shared model.
H3 **Play**: a `step_flip` primitive (push toward the step so it blocks sliding and the cube tips over its leading edge — extrinsic
   dexterity) increases step-assisted flips and raised / tilted poses for every effector family.
H4 **Transfer**: a feasibility-aware, fixture-aware transfer term (bonus for outcomes other tools achieved, decayed by this tool's failed
   attempts; env-contact outcomes included) at least matches independent play on own coverage / flips / step flips at matched budgets,
   and the downstream skill-MPC success of the per-arm model is the readout.

## What is NOT changed
Object model, effector library, split, evaluation starts / goal classes, success criterion (≤ 30° held 3 ticks), guard / memory rules.
Phase 1 / 2 results are untouched (`results/oplay`, `results/oplay2`); 2.1 writes to `results/oplay21`.
