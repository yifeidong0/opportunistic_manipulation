# Phase 2.2 failures and negative results

## F1 · retrieved primitives stuck on unreachable tool orientations (found 11:00)
The generic generator allowed tool orientations up to ~81° from vertical; the arm cannot reach many of them, so the TCP hovered
without reaching its waypoint and the intention timed out after 60 ticks with the object untouched (marker trial 0: three such
intentions in a row, error 90° → 90°). Stall detection only fired at the last waypoint. Fix: reachable cone (tool z component
< −0.5, as Phase 2.1), stall detection at any waypoint when not in contact, and per-episode exclusion of library records that did
nothing. Eval-A cells before the fix are kept and labelled (lib / oracle); re-runs are lib2 / oracle2.

## F2 · effect-space quality-diversity did not beat random generic sampling (8 000 ticks, seed 32)
Own effect bins apple 48 (QD) vs 50 (random θ, no effect scoring), fork 33 vs 32; flips 9 vs 7 and 1 vs 1. At this budget the
generic parameter space is explored about equally well by uniform sampling; the QD terms (elite perturbation, kNN effect novelty)
add no measurable coverage. Kept as a negative result for H2; a single seed, so no significance claim either way.

## F3 · unsafe-force stops are frequent
27 % of G1 play episodes ended on the 80 N safety rule and 22 % of primitives exceeded 60 N peak force; in evaluation such a stop
ends the trial. Mitigations: downward presses capped at 8 mm depth, library-force penalty in the empirical prior. Not yet
re-measured.

## F4 · a learned skill-effect model (parameters → terminal effect) is not predictive at this data scale (11:10)
Ensemble MLP (5 × 2 × 128) on 3 905 G1 records: held-out rotation error on moved records 32° leave-one-effector-out (apple; predicting
zero: 33°), 42° within-effector 70/30 split (zero: 39°), 35° pooled-14 + 70 % apple (zero: 39°); kNN is no better (32–40°). Only the
unsafe-force flag carries signal (p 0.33–0.43 on unsafe vs 0.14–0.21 on safe). Flip probability is weakly separable only in-distribution.
Conclusion: with ~270 records per effector the terminal effect of a generic contact primitive is not a smooth function of its parameters
(contact timing and geometry decide it); the effect library is useful as a *retrieval* and *exploration* index, not as a predictor.
The tick-level world model therefore stays the selector; the effect model is kept out of the planner (effect_library.model: false).

## F5 · planner v2's "stall at any waypoint" rule ended good intentions after ~17 ticks (found 11:20)
The v2 rule (TCP moved < 3 mm in 6 ticks while not in contact) fires while the controller converges slowly onto a waypoint
(proportional slow-down near the target, rotation lag). In the v2 cells 50–80 % of intentions ended as "stalled" with ≈ 0° gain
(hybrid marker: 18 of 23; library apple: 11 of 17), and the oracle re-run dropped (apple 9/14 vs 13/15). Fix (v3): an intention is stuck
only when the residual to its current waypoint (position + 0.1 × rotation) stops decreasing over 6 ticks. v2 cells are kept as measured.

## F6 · "model only" cells were hybrids (found 12:40)
With the generic generator the planner applied the library prior whenever `w_library > 0` (config default 1.0), so `skill_model`
and `skill_hybrid` ran the same selector; the model-only cells (model_g1wide, model_bigft) duplicate the hybrids. Fixed: model-only
sets `w_library = 0`. The duplicated cells were moved to `results/oplay22/eval_dup/` and model-only is re-run.

## F7 · geometry-derived flip proposals did not raise flip success (13:05)
Moment-directed candidates (tipping direction and pivot edge from the required rotation; high back-side pushes and top press-drags
with a lever arm about the pivot; fixture used as a pivot block when it lies ahead) plus effect-stratified retrieval: flip-only cells
oracle 2/20 (v5) vs 4/15 (v3), hybrid 3/20. Flips in play happen (apple 23 of 271 primitives) but re-instantiating them at the
evaluation poses rarely tips the object; in 30-trial cells flip90 is 2/40 for every selector, including the oracle. The flip goal is
the unsolved third of the protocol; the mechanism needed is force-controlled edge pressing (contact-phase feedback), not a better
proposal distribution or a better selector.
