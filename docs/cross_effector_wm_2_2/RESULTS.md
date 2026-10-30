# Phase 2.2 results — generic contact primitives, effect-indexed experience (2026-10-30, in progress; numbers as of 11:20)

Page: https://claude.ai/artifact/HjXExa98wYLi2rbb97HUK9 (refreshed every 30 min; unfinished cells shown as "not run").
Targets (user): skill-MPC success ≥ 80 % in-domain, ≥ 50 % zero-shot on the five unseen effectors. All numbers below are measured.

## 1. Executive summary (interim)
- **Generic primitives raise the physical ceiling on the effectors that work and leave the hard ones hard.** With one parametrised
  contact-screw primitive (no named families, effects measured) the oracle selector at 200 actions reaches apple 13/15, marker 10/15,
  but fork 6/15 and sugar box 4/15: 33/60 = 55 % overall (Phase 2.1 oracle, hand-designed families: 31/60). 11 of the 60 oracle trials
  ended on the 80 N safety stop.
- **Selection is the gap.** Library-only selector 15/60 (25 %), hybrid with the fine-tuned model 13/60 (22 %), model-only 9/30 (30 %, two
  effectors), random 5/60. Phase 2.1 best at 200 actions: 19/60 (32 %). In-domain target 80 % not reached as of 11:20.
- **Unseen effectors (zero-shot) moved up.** Library selector 10/30 (33 %) on the first two unseen effectors, hybrid 4/15; few-shot
  calibration play (3 000 ticks, goal-free) 11/30 (37 %) and 5/15. Phase 2.1 zero-shot: 20/75 (27 %). Target 50 % not reached yet.
- **Play is cheap and generic**: 15 effectors × 16 000 ticks in 3–4 min each; flips, large rotations and fixture contacts emerge
  without a flip primitive (apple 28 flips, 65 effect bins). Effect-space quality-diversity did not beat random generic sampling (F2).
- **Negative result on prediction from parameters**: a learned skill-effect model does not beat predicting zero on held-out
  records (F4); the terminal effect of a generic primitive is decided by contact timing, so the tick-level world model stays the selector.
- **Fixes in flight (planner v3)**: reachable tool cone 45°, stall detection at any waypoint, failed-record exclusion, hold at goal,
  execution force reflex (back off above 45 N); GPU-trained wide model (7 × 512, 6 000 steps, 0.4 M transitions) → eval C.

## 2. What was run
See `RUN_LOG.md`; cells under `results/oplay22/{eval,eval_ood,eval_long,eval_abl}`.

## 3. Credibility notes
15 trials per cell (Wilson ± ~20 points); oracle = ceiling diagnostic with 8 candidates, never the method; planner versions v1/v2/v3
are kept as measured and labelled; zero-shot and few-shot reported separately; single play seed per pass.

## 4. Go / no-go and next experiments
(filled at the end)
