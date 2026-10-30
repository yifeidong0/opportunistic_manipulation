# Results — Phase 2.1: making the cross-effector world model usable for control
Status (2026-10-30 05:30): **running** (v1 control cells done; models training). Tables: `RESULTS_TABLES.md` (regenerated every 30 min from logs). Page: artifact "Skill-Level Cross-Effector Control".
All numbers are measured; cells not finished are marked not run. Phase 1 / 2 results are untouched.

## 1. Executive summary (filled as cells finish)
- **Diagnosis (measured on Phase 2 logs and the Phase 2 model).** (a) The planner never proposed the primitive that produces flips in play
  (press-drag), and a 15-tick horizon re-planned every 2 ticks cannot complete a 30–60-tick primitive. (b) Rollouts moved the effector
  kinematically through the object; a contact-constrained TCP raises event-level flip recall of the *same* model from 47 % to 53 % on
  fresh play data (103 flip windows) and from 59 % to 76 % on the validation split (17 windows). (c) Pessimistic scoring alone produced
  paralysis (a do-nothing twist chosen 20 times in a row); a no-progress penalty is required with it. (d) Primitive execution itself was
  unreliable: press-drag completed 8 % of attempts with the sugar box in play.
- **Primitive reliability (closed-loop unit tests, 10 starts near the step, 90 ticks):** press-drag apple 6/10 → 8/10, sugar box 2/10 → 6/10
  (tilted edge press, relaxed continuation screen, longer timeouts), fork 3/10. Pushing the cube against the 15 mm step makes it climb,
  never tip (0/6, max tilt 2–6°): the step-assisted flip in this scene is a press-drag toward the fixture, not a push.
- **Data:** goal-free play costs 42 s per 4 000 ticks without a model in the loop; three extra passes add 180 k transitions to the 60 k of
  Phase 2; pass B23 (60 k) is a held-out test pass never trained on.
- **Control (v1, generator v3, 15 trials per cell, 4 effectors = 60 trials per policy; yaw90 / yaw180 / flip90):**
  closed-loop simulator oracle selecting among the same primitives **21/60** (sugar box 3, apple 6, fork 8, marker 4; flips 12/20,
  yaw90 7/20, yaw180 2/20) — the ceiling of this primitive set with perfect prediction; template-only (geometric expected outcome)
  **9/60** (all flips); skill-MPC with the **Phase 2 model 6/60**; random primitive **1/60**; Phase 2 play-proposal MPC was 1/60.
  So the skill-level planner lifts the oracle ceiling from the Phase 2 CEM regime to 35 %, but the Phase 2 model still selects worse
  than the geometric template: the model, not the planner, remains the bottleneck for the learned method. Yaw goals are the weak
  class for every selector (oracle 9/40, all others 2/40): off-centre pushes rotate the cube 15–40° per primitive and 120 actions
  allow ~3 primitives.
- **Model and transfer:** filled when the pooled-data models (big 7×384, mid 5×256) and the arms finish.

## 2. What was run
See `RUN_LOG.md`. Evaluation protocol unchanged from Phase 2 (5 fixed held-out starts × yaw90 / yaw180 / flip90, success ≤ 30° held
3 ticks, 120 actions). Policies: skill_random, skill_template, skill_oracle (closed-loop simulator selection, diagnostic), skill_model
with the Phase 2 model / mid model / big model. v0 evaluations (generator before the edge-press fix) are kept in `results/oplay21/eval_v0`.

## 3. Credibility notes
One play seed per pass; 15 trials per evaluation cell (Wilson intervals ± ~20 points); the oracle is a diagnostic, never the method;
test-pass diagnostics use the real executed actions open loop (they measure prediction, not control).
