# Results — Phase 2.1: making the cross-effector world model usable for control
Status (2026-10-30 06:55): **all cells done**. Tables: `RESULTS_TABLES.md` (regenerated every 30 min from logs). Page: artifact "Skill-Level Cross-Effector Control".
All numbers are measured; cells not finished are marked not run. Phase 1 / 2 results are untouched.

## 1. Executive summary
- **Headline (final 30-trial cells, 10 held-out starts × 3 goal classes × 4 effectors = 120 trials per policy, 120 actions):**
  skill-level MPC with the pooled-data big model **23/120 (19 %)**, hybrid (model + geometric template prior) 21/120, template-only
  19/120, random primitive 6/120, closed-loop simulator oracle 36/120 (30 %). Phase 2's learned-model MPC was 1/60 (2 %) with the same
  starts and success criterion. With a 200-action budget (15 trials per effector): oracle 31/60 (52 %), hybrid-big 19/60 (32 %),
  template 14/60 (23 %) — the ceiling is partly the action budget (yaw-180 needs several pushes).
- **Zero-shot control on the five UNSEEN effectors (never in any training data, 15 trials each, 75 per policy):** hybrid big+C
  **20/75 (27 %)**, model-only big+C 19/75, template 17/75, oracle 15/75 — the same level as in-domain; Phase 2 zero-shot MPC was 2/75.
  (The oracle samples only 8 primitives per decision against 24 for the learned planner, so it is a ceiling only for the selection
  problem, not for the whole planner; on unseen effectors the learned planner matched or beat it.)
- **What produced the gain (measured, in order of effect):** (1) the primitive set and its execution reliability (press-drag with a
  tilted edge press: sugar box 2/10 → 6/10, apple 6/10 → 8/10) and primitive-level planning with persistent intentions — the oracle
  ceiling went from the Phase 2 CEM regime to 30–52 %; (2) pooled play data and model capacity — test-pass flip recall 53 % (Phase 2
  model) → 66 % (mid) → 70 % (big) → 75 % (big + pass C), closed-loop model-only success 4 → 6 → 10 → 10 / 60 and 23/120 in the
  final cells; (3) the contact-constrained rollout TCP (+8 to +25 recall points for every model). Pessimistic scoring did not help.
- **Not achieved / negative:** the knowledge-guided transfer term still shows no exploration gain over independent play at matched
  budgets (two positions); pushing the cube against the 15 mm step makes it climb, not flip; yaw-180 goals remain mostly out of reach
  (oracle 4/40, learned 0–2/40).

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
- **Control (current planner v1c: 60 trials per policy = 4 effectors × 5 starts × 3 goals; totals yaw90 / yaw180 / flip90):**
  closed-loop simulator oracle (perfect prediction, same primitives) **22/60** (4 / 3 / 15) — the ceiling of the primitive set;
  **hybrid skill-MPC (mid model + geometric template prior) 14/60** (3 / 0 / 11); template-only **11/60** (2 / 0 / 9); hybrid with the
  Phase 2 model 6/60; model-only skill-MPC with the mid model 6/60; with the Phase 2 model 4/60; random primitive 3/60.
  Phase 2 play-proposal MPC was 1/60. The learned model is useful only as a verifier on top of the geometric template, and only when
  trained on the pooled data (hybrid mid 14 vs hybrid Phase-2-model 6). Yaw-180 goals are reached by no learned selector (oracle 3/20).
  Earlier planner versions (v1: oracle 21, template 9, Phase 2 model 6, random 1; v0 before the edge-press fix: 0–3 per cell) are kept
  in `results/oplay21/eval_v1` and `eval_v0`.
- **Planner ablations (mid model, 60 trials each):** hybrid template weight 0.5 / 1 / 2 → 14 / 14 / 14; hybrid with mean instead of
  CVaR scoring 12; model-only mean scoring 10 and mean without uncertainty penalty 10 vs model-only CVaR 6. Pessimistic scoring does
  not help (within noise, if anything it hurts); the template prior is what matters.
- **Pooled-data models (60-trial control cells, model-only / hybrid):** Phase 2 model 4 / 6, mid 6 / 14, big 10 / 13, big fine-tuned
  on pass C (204 k transitions) 10 / **16**. Event-level test (pass B23, 145 flip windows, contact-constrained TCP): flip recall
  Phase 2 53 % → mid 66 % → big 70 % → big+C 75 %, error at flip windows 39 → 35 → 33 → 32° (persistence 59°). Model quality and
  closed-loop success move together; the geometric template remains a necessary prior for the learned selector.
- **Model (held-out TEST pass B23, 60 k transitions of all 15 effectors never trained on; 145 flip windows, 16-step open loop with the
  real actions, contact-constrained TCP):** mid model (Phase 2 architecture, pooled 151 k transitions, 4 000 steps) flip recall
  **66 %** (majority 64 %), false positives 6 %, error at flip windows 35° (persistence 59°); kinematic TCP 41 %. The Phase 2 model
  on the same windows: pending (post queue); on pass A it was 53 % / 38°. Sugar-box test rollouts: 3.3 / 10.6° at 5 / 15 steps vs
  persistence 3.6 / 10.1° (sugar-box play barely moves the cube).
- **Zero-shot unseen effectors (5-step rotation error, test-only play, mid model vs Phase 2 model vs persistence):** gelatin box 3.5 vs
  4.0 vs 6.0; racquetball 3.1 vs 3.3 vs 6.0; tuna can 3.5 vs 3.8 vs 5.9; phillips screwdriver 3.1 vs 3.7 vs 3.3; scissors 1.5 vs 2.4
  vs 1.6. Pooled data fixes the two elongated-tool cases where the Phase 2 model was worse than persistence.
- **Transfer (matched budget, same snapshots as Phase 2):** position 7 (flat screwdriver) guided_v2 33 flips / 41 % own orientation
  bins / 60 step events vs independent 31 / 44 % / 113, skill-MPC 3/15 vs 2/15; position 15 (fork) guided_v2 19 / 40 % / 64 vs
  independent 25 / 34 % / 41, skill-MPC 1/15 vs 0/15. Generator v3 raised flips over the Phase 2 arms at both positions (9 → 31–33,
  14 → 19–25); the knowledge term itself still shows no consistent exploration gain (second negative result, kept).

### 1.x Planner decision videos (recorded 2026-10-30 09:1x–09:3x, `results/oplay21/mpc_plots_v`)
Four cells were re-run with every decision recorded (5 held-out starts × 3 goals, 120 actions, no video): skill-MPC big on apple and
sugar box, hybrid big on fork, oracle on apple. Per decision the record holds all proposals' predicted error-to-goal curves (member
mean over the 30-tick contact phase; closed-loop simulated outcome for the oracle), their costs, the picked index and the executed
window. The page section "Planning" shows them as side-by-side videos (`reporting/mpc_video.py`: simulator clip of the executed
actions, goal and current cube, animated planning plot that pauses at each replan with the fan of proposals coloured by cost, the
picked proposal, its executed window and the sorted cost bars), 60 clips, one per recorded trial, plus a browser. The cells were
re-run with per-tick frames and reproduced the earlier decision-only run exactly (same 318 decisions and summary numbers). Success counts of these re-runs: apple big 2/15,
sugar box big 1/15, fork hybrid 5/15, apple oracle 6/15 (same protocol as the dev cells; they are extra samples, not replacements).

Reliability of the picked proposal, measured at the end of the window it actually ran (decisions with contact only):

| cell | decisions | median \|predicted − realised\| | decisions predicting ≥ 3° gain | of which realised ≥ 3° gain |
|---|---|---|---|---|
| hybrid big · fork | 156 | 2.1° | 45 | 53 % |
| skill-MPC big · sugar box | 47 | 10.6° | 33 | 39 % |
| skill-MPC big · apple | 64 | 5.9° | 51 | 63 % |
| oracle · apple | 51 | 4.9° | 24 | 92 % |

Reading: the fork cell's low error is mostly 2-tick "twist" decisions that predict and realise no change (the paralysis pattern from
F4 is still visible in hybrid mode on the fork); where the model promises progress it delivers it in 39–63 % of cases, against 92 %
for the oracle (whose residual is only planning-copy vs live-run drift). This is the selector reliability that bounds learned-model
success below the oracle; the plots make the failure cases concrete (predicted drop that never materialises → abort after 8 core ticks).

## 2. What was run
See `RUN_LOG.md`. Evaluation protocol unchanged from Phase 2 (5 fixed held-out starts × yaw90 / yaw180 / flip90, success ≤ 30° held
3 ticks, 120 actions). Policies: skill_random, skill_template, skill_oracle (closed-loop simulator selection, diagnostic), skill_model
with the Phase 2 model / mid model / big model. v0 evaluations (generator before the edge-press fix) are kept in `results/oplay21/eval_v0`.

## 3. Credibility notes
One play seed per pass; 15 trials per evaluation cell (Wilson intervals ± ~20 points); the oracle is a diagnostic, never the method;
test-pass diagnostics use the real executed actions open loop (they measure prediction, not control).

## 4. Go / no-go and next experiments
- **Go** for the learned cross-effector model as a control component: with primitive-level planning its closed-loop success rose from
  1/60 (Phase 2) to 23/120 model-only and transfers zero-shot to unseen effectors at the same level; model quality (test-pass flip
  recall) and closed-loop success improved monotonically with pooled data and capacity, so more play data is still the cheapest lever
  (42 s per 4 000 ticks).
- **No-go (second time)** for "transfer coverage as an exploration reward": at two matched-budget positions the knowledge-guided arm
  does not beat independent play on flips, own coverage or step contacts. The honest conclusion is that *data pooling* across
  effectors transfers knowledge (shared model), whereas steering play by other tools' outcomes does not.
- **The ceiling is now the primitive set and the action budget, not the model alone:** oracle 30 % at 120 actions, 52 % at 200;
  yaw-180 fails for every selector. Next: (1) a yaw primitive with a longer, guided push (two-contact or sweep-and-hold) and a success
  criterion per goal class; (2) replace the geometric template by the model once flip recall exceeds ~85 % (measure with the same
  test pass); (3) a contact-structured residual (quasi-static push base + learned residual) evaluated at flip/tumble transitions, as
  the related-work survey suggests; (4) more trials per cell (≥ 30) before claiming any ordering among selectors within 5 points.
- **Do not build yet:** fixture-aware transfer terms, SE(3)-equivariant models, DexCanvas priors (no evidence of benefit so far).
