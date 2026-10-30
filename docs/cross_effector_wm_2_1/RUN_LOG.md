# Run log — Phase 2.1 (branch `oct_30_cross_effector_wm_2_1`)
All times CET, 2026-10-30. Every job is a guarded systemd unit (`scripts/guard/launch.sh` / `queue.py`), logs in `results/logs/p21_*.log`.

| time | event |
|---|---|
| 04:38 | branch created from Phase 2 final state; PLAN.md; related-work survey delegated (RELATED_WORK.md, 43 verified entries) |
| 04:45 | code: contact-constrained TCP in rollouts (`features.compose tcp_mode=projected`), pessimistic CVaR scoring (`cem_mpc`), skill-level MPC (`planning/skill_mpc.py`), step-flip primitive, attempt bookkeeping + feasibility-aware transfer (`archive.transfer_mode=v2`), flip-recall diagnostic (`reporting/flip_recall.py`) |
| 04:50 | diagnostics on the Phase 2 model: flip recall 59 % → 76 % with projected TCP (validation split, 17 flip windows); open-loop whole-primitive sequences never reach the cube within 30 ticks (navigation) → skill MPC evaluates the post-navigation core |
| 04:55 | play pass A launched (15 effectors × 4 000 ticks, seed 21, 5 parallel): 42 s per 4 000 ticks, 60 008 transitions |
| 04:58 | control evaluations v0 launched (random / template / Phase-2-model skill MPC on 4 effectors + oracle on 2) |
| 05:00 | play pass B launched (seeds 22 / 23; B23 = held-out test pass); chain: pass B → model training (big 7×384 / mid 5×256, 4 000 steps, pooled P2+A+B22) → test diagnostics + skill-MPC evals; transfer arms at positions 7 / 15 chained |
| 05:03 | pass B done; training started (big: 200 steps / 125 s) |
| 05:05 | primitive unit tests: step-flip push 0/6 (cube climbs the 15 mm step instead of tipping) → renamed step_climb with env-contact outcome; press-drag apple 6/10, sugar box 2/10 |
| 05:12 | generator v3: tilted edge press (β ∈ {0, 0.35, 0.6}), relaxed continuation screen, faster press descent, press timeouts 60 / 70 → press-drag sugar box 6/10, apple 8/10, fork 3/10 |
| 05:15 | play pass C launched (seed 24, generator v3); 30-min refresh loop started; page v1 |
| 05:20 | page v1 published: https://claude.ai/artifact/FjC67pu5qB7mdjRJXyTY5f ; v1 evaluation queue (generator v3, closed-loop oracle) running; big model 500/4000 steps (~90 min total), mid 1000/4000 |
| 05:29 | v1 control cells done: oracle 21/60, template 9/60, Phase 2 model 6/60, random 1/60 (yaw goals 2/40 for all non-oracle); kept in `results/oplay21/eval_v1` |
| 05:33 | position-7 arms done: generator v3 lifts flips 9 → 31 (independent) / 33 (guided_v2); knowledge term still no gain (step events 60 vs 113); skill-MPC 3/15 vs 2/15 |
| 05:40 | hybrid policy (model + geometric template prior) added; mid-model tests/evals split into their own chain |
| 05:48 | planner primitive mix tuned for yaw goals (approach 0.40 with off-centre deeper pushes, twist 0.02, approach timeout 36); v1c queue (20 cells) re-runs all controls, Phase 2 model and hybrid; big model 1400/4000 |
