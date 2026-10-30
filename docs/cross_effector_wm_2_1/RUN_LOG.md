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
| 05:48 | mid model done (44 min, 151 k transitions): held-out 3.3° @5 vs persistence 4.2°; sliding mode 5.7° vs 6.9° |
| 06:02 | v1c cells done: oracle 22/60, hybrid-mid 14/60, template 11/60, mid 6/60, hybrid-P2 6/60, P2 4/60, random 3/60; position-15 arms done; mid test pass: flip recall 66 % |
| 06:05 | planner ablations with the mid model launched (cvar vs mean, no uncertainty penalty, template weight 0.5 / 2); big model 3000/4000 |
| 06:11 | big model done (67 min, 7×384, 151 k transitions): held-out 2.8° @5 (mid 3.3, persistence 4.2) |
| 06:19 | big-model cells done: model-only 10/60, hybrid 13/60; test pass flip recall P2 53 % → mid 66 % → big 70 %; zero-shot big best on 4 of 5 unseen effectors; planner ablations: pessimism no gain; pass-C fine-tune 800/1500 |
| 06:22 | final 30-trial cells (10 starts) for oracle / template / random / big / hybrid-big launched; step-assisted flip clips extracted from play logs (41 episodes with video) |
| 06:33 | pass-C fine-tune done (204 k transitions): test flip recall 75 %; hybrid 16/60 (best learned); 200-action ceiling cells running; zero-shot CONTROL cells on the five unseen effectors launched (hybrid big+C, model-only, template, oracle) |
| 06:46 | 30-trial cells done: big 23/120, hybrid 21/120, template 19/120, random 6/120, oracle 36/120; 200 actions: oracle 31/60, hybrid 19/60, template 14/60 |
| 06:52 | zero-shot control on the five unseen effectors done: hybrid big+C 20/75, model-only 19/75, template 17/75, oracle 15/75 (Phase 2: 2/75); final aggregation and page v5 |
| 09:10 | planner decision plots: 4 cells re-run with full per-proposal predicted curves recorded (`jobs/p21_mpc_plots.txt`, 318 decisions); `reporting/mpc_decisions.py` → `data/mpc_decisions.json`; page v6 adds the Planning section (highlights, browser, predicted-vs-realised scatter) |
| 09:35 | planner videos: the 4 recorded cells re-run with per-tick frames (`jobs/p21_mpc_videos.txt`, identical decisions), `reporting/mpc_video.py` side-by-side clips for all 60 trials (12 MB web), page v7 replaces the static panels with videos |
