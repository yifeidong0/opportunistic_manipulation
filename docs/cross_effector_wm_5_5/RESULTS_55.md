# Phase 5.5 results

Updated: 2026-11-26 07:27 CET. Status: **FINAL. Sealed Test55 common prefix complete (primary, 144 trials per arm, all seven arms); all 96 roots complete for the five learner arms (secondary, 288 trials each).** Only verified numbers appear here; everything else is marked pending.

## Gate 0: measurement contract (final)

**Verdict: pass.** The native action interface is consistent and replayable, the Phase 5.4 controller reset is harmless, and the new runner reproduces Phase 5.4 exactly. Remaining divergence between restored and uninterrupted execution is contact sensitivity, not an interface error.

Replay audit (scripts/v55/gate0_55.py; analysis/replay_audit55.json). Twelve training roots of the 5.5 salt; per root a short live slide first puts the controller in a used state, then a slide, a table pivot (where admissible), a yaw arc and an 8 mm refinement slide are each executed from the same snapshot in several ways. Final object pose differences over 39 primitive executions:

| Comparison | Median | Max | What it tests |
|---|---|---|---|
| Restored executions repeated 3× | 0 mm, 0° | 0 mm, 0° | Restore determinism |
| Full restore (controller internals + drive targets) vs canonical restore | 0 mm, 0° | 0 mm, 0° | Whether the 5.4 controller reset matters |
| Logged native commands replayed after a restore vs the restored execution | 0 mm, 0° | 0 mm, 0° | Action logging and alignment |
| Uninterrupted vs restored execution (executor in the loop) | 2.3 mm, 0.4° | 79.8 mm, 36.5° | Contact warm-start sensitivity |
| Uninterrupted actions replayed after a restore vs uninterrupted | 1.3 mm, 0.4° | 9.9 mm, 4.5° | Same, open loop |

Additional finding: the 8 mm refinement slide moved the box 6–110 mm (median about 15 mm) because navigation contact and pushing dynamics dominate the commanded length. Small refinements therefore need calibration before they can serve precision (PLAN_55 §5.1).

Reproduction (results/phase_5_5/eval/repro54): mpc55 on Phase 5.4 sealed roots with the original seed reproduced the recorded T0 and Full54 trials exactly (reorientation roots 200–203 and repose roots 201–202; identical selections, tick counts and final errors; T0 repose rows pending at this update).

Panel independence: no scene-seed collision between the Phase 5.5 panels (1 352 roots) and 8 932 seeds recorded in Phase 5.0–5.4 results.

Action-log alignment: in the new logs, every trial has one more state than commands, and the command count equals executed plus hold ticks (checked on reproduction trials).

## Teacher: T0 and T1 on Dev55

All arms use the same Dev55 roots (200–223) and goals. T0 = Phase 5.4 one-step simulator selector, original decision limits. T0ext = T0 with up to 24 decisions (tick caps unchanged). T1a = T0ext + multi-scale refinement candidates + tolerance-aware hinge selection cost (selected as T1).

| Arm | Reorientation | Reposition | Repose | Physical losses | Repose median final rotation / position (all trials) |
|---|---|---|---|---|---|
| T0 | 18/24 | 22/24 | 8/24 | 0 | 6.0° / 4.1 cm |
| T0ext | not run | not run | 11/24 | 0 | 4.3° / 3.8 cm |
| T1a | 7/7 (partial) | 11/11 (partial) | **16/24** | 0 | 5.4° / 1.4 cm |

Paired on common trials (exact sign test on discordant pairs; root-clustered bootstrap): T1a vs T0 34 vs 24 of 42 (10 vs 0 discordant, p = 0.002; +23.8 pp, 95 % [+11.1, +38.9]); T1a vs T0ext on repose 16 vs 11 of 24 (5 vs 0, p = 0.062); T0ext vs T0 on repose 11 vs 8 of 24 (3 vs 0, p = 0.25). Interpretation: most of T1's gain comes from refinement candidates and the tolerance-aware cost, not from the extra decisions. The T1a reorientation / reposition runs were paused for GPU heat (DECISIONS D16) and resume later; Test55 measures T1 on all tasks.

Failure note (all arms): in 2–6 % of trials a safety abort leaves the tool where every candidate's approach path is rejected as out of workspace; 6 of 288 sealed Phase 5.4 trials for both T0 and Full54 ended this way.

Training collection: T0 on roots 1000–1079 (reorientation stopped at 52 roots, repose at 39, reposition complete) gave 117 successful trajectories in D1 (38 / 63 / 16); collection continues with T1, recovery trials first (roots 1200–1239), then roots 1100–1159.

## Route A: tiny-fit (PLAN_55 §7.2 step 2)

**First attempt failed (diagnosed, repair running).** Diffusion Policy and BC control were each fitted to 12 successful T0 training trajectories (4 per task; 2 561 windows), 4 000 steps, batch 256. Closed-loop replay of the Diffusion Policy from the same 12 training starts: **0 / 12** successes, no physical losses; 60–171 safety pauses per trial, all `tcp_out_of_workspace`.

Diagnosis:

- Underfitting on the training windows: open-loop first-command error (mean squared, commands in [−1, 1]) 0.05–0.16 per execution phase; final 0.071 (Diffusion Policy) and 0.087 (BC control). The tool path left the teacher's path by 2–10 cm within 10 ticks; in reposition and repose the teacher descends to 2–3 cm above the table before contact while the policy stayed near 10–13 cm.
- Normaliser risk: features constant in the small training set received a 0.001 scale floor, so unseen contacts could produce very large network inputs.

Repair: scale floor 0.01 and normalised inputs clipped to ±8; batch 512, learning rate 3e-4. Closed-loop replay from the same 12 training starts as the fit improved (training-window first-command error):

| Checkpoint | Training-window error | Replay successes | Early stops |
|---|---|---|---|
| 4 000 steps, batch 256 (first attempt) | 0.071 | 0 / 12 | 0 |
| 4 000 steps, batch 512 | 0.0064 | 2 / 12 | 0 |
| 16 000 steps, batch 512 | 0.0017 | **6 / 12** (reorientation 3/4, reposition 2/4, repose 1/4) | 3 |

**Interface check passed**: with an adequate fit the native command interface reproduces teacher behaviour. Remaining failures coincided with the tool leaving the workspace (policy outside the workspace box in 29 % of ticks, mostly y < −0.36 m; teacher 0.6 %), which triggered 46–117 safety pauses per failed trial. A common workspace reflex was added to the policy harness for all subsequent policy evaluations (DECISIONS D18).

## Route A: first Diffusion Policy on novel roots (Smoke55)

A_DP_S1: trained on D1 (117 successful T0 trials, 105 in the training split, 19 286 positive windows; training stopped at step 13 600 of a 20 000-step schedule to free the GPU). Smoke55 = 8 untouched roots × 3 tasks, policy harness of DECISIONS D18. Two checkpoints compared:

| Checkpoint | Reorientation | Reposition | Repose | Total | Physical losses | Held-out first-command error |
|---|---|---|---|---|---|---|
| step 6 000 (best held-out error) | 4/8 | 4/8 | 0/8 | 8/24 | 0 | 0.0549 |
| step 13 600 (EMA at stop) | 4/8 | 6/8 | 1/8 | **11/24** | 2 | 0.058 (last evaluation, step 12 000) |

Paired: 5 vs 2 discordant (p = 0.45). The step-13 600 checkpoint is used as A-DP-S and for DAgger round 1 (DECISIONS D22). Held-out action error and closed-loop success disagree; the closed loop selects. Repose remains weak (16 repose demonstrations in D1). For orientation only, Phase 5.4 reported Full54 at 37.5 % on its sealed full-pool panel; Smoke55 has no MPC arms, so no paired comparison is claimed here.

Goal use (scripts/v55/dpgoal55.py, tiny-fit policy, 256 held-out windows): swapping the goal features for another trial's goal changes the first two sampled commands 26× more than resampling the diffusion noise (mean squared difference 0.0076 vs 0.0003); zeroing the goal changes them 72× more.

## Route B: offline reference on held-out Dev55 decisions

scripts/v55/wmoff55.py on 943 held-out decision groups recorded by the Dev55 teacher runs (10 871 simulated candidates; refinement = true settled motion < 2 cm and < 10°). Errors are settled-end prediction errors of the outcome each model uses for selection; ranking uses the trial's true goal (settled goal cost without the preparation term).

| Model | Refinement rot / pos median (p90) | Face change rot / pos median | Flip precision / recall | Loss Brier | Regret mean / median | Top-1 recall | Spearman ρ |
|---|---|---|---|---|---|---|---|
| No-motion baseline | 3.4° / 0.8 cm (8.2° / 1.7) | 90.9° / 11.0 cm | – / 0 % | 0.020 | 28.6 / 13.3 | 28 % | – |
| Full54 | 7.5° / 2.7 cm (16.6° / 5.5) | 82.5° / 8.5 cm | 25 / 0.2 % | 0.019 | 17.1 / 3.9 | 55 % | 0.4 |
| F_mix_A1 (5.4 mixture) | 5.0° / 1.9 cm (30.9° / 4.7) | 82.1° / 9.4 cm | 23 / 40 % | 0.019 | 20.6 / 5.6 | 47 % | 0.3 |

| B-newdata (Full54 recipe, teacher-collected data) | 6.6° / 2.4 cm (14.9° / 4.9) | 80.2° / 8.7 cm | 71 / 15.5 % | 0.020 | 17.0 / 5.1 | 49 % | 0.4 |

Two measured deficits define Route B's targets: on refinement-scale candidates Full54 is worse than predicting no motion (7.5° / 2.7 cm vs 3.4° / 0.8 cm), and it almost never predicts a support-face change (recall 0.2 % of 413 true flips). **Data-only control (B-newdata)**: replacing Full54's learner-visited branches with teacher-collected branches (7 757 vs 8 344 training episodes; same recipe and steps) raises flip precision / recall to 71 % / 15.5 % and slightly reduces refinement error, but does not improve same-root ranking (top-1 recall 49 % vs 55 %, median regret 5.1 vs 3.9). The combined model (mixture + precision + ranking) is training; closed-loop Dev55 screens are running.

## Dev55 closed-loop comparison (development panel)

Same 24 Dev55 roots and goals per task for every arm; full candidate pool for MPC arms; policy harness of DECISIONS D18 for policy arms. Generated by scripts/v55/mdtab55.py from results/phase_5_5/analysis/dev55_all.json. Arms with n < 72: T1 reorientation / reposition and Full54 24-dec. were paused for capacity.

| Arm | Reorientation | Reposition | Repose | Total | Physical losses |
|---|---|---|---|---|---|
| T0 teacher (privileged) | 18/24 | 22/24 | 8/24 | 48/72 | 0 |
| T0, 24 decisions (privileged) | – | – | 11/24 | 11/24 | 0 |
| T1 teacher (privileged) | 7/7 | 11/11 | 16/24 | 34/42 | 0 |
| Full54 MPC, 5.4 limits | 9/24 | 14/24 | 0/24 | 23/72 | 8 |
| Full54 MPC, 24 dec. | 7/24 | – | – | 7/24 | 10 |
| B-newdata MPC, 5.4 limits | 6/24 | 12/24 | 1/24 | 19/72 | 10 |
| B-newdata MPC, 24 dec. | 9/24 | 14/24 | 1/24 | 24/72 | 19 |
| B-combined MPC, 5.4 limits | 10/24 | 13/24 | 3/24 | 26/72 | 6 |
| B-combined MPC, 24 dec. | 14/24 | 15/24 | 5/24 | 34/72 | 10 |
| B-final MPC, 24 dec. | 15/24 | 16/24 | 6/24 | 37/72 | 11 |
| BC control (S data) | 0/24 | 4/24 | 0/24 | 4/72 | 3 |
| Diffusion Policy S | 11/24 | 16/24 | 1/24 | 28/72 | 9 |
| Diffusion Policy SR | 11/24 | 13/24 | 2/24 | 26/72 | 5 |
| Diffusion Policy DA | 11/24 | 14/24 | 1/24 | 26/72 | 16 |

Paired comparisons on common trials (exact sign test on discordant pairs; root-clustered bootstrap):

| Comparison (A vs B) | Common trials | A | B | A only / B only | Sign test p | Difference, 95 % root bootstrap |
|---|---|---|---|---|---|---|
| T1 teacher (privileged) vs T0 teacher (privileged) | 42 | 34 | 24 | 10 / 0 | 0.002 | +23.8 pp [+11.1, +38.9] |
| Diffusion Policy SR vs Diffusion Policy S | 72 | 26 | 28 | 15 / 17 | 0.860 | -2.8 pp [-16.7, +9.7] |
| Diffusion Policy DA vs Diffusion Policy SR | 72 | 26 | 26 | 13 / 13 | 1.000 | +0.0 pp [-12.5, +11.1] |
| Diffusion Policy S vs BC control (S data) | 72 | 28 | 4 | 25 / 1 | 0.000 | +33.3 pp [+22.2, +43.1] |
| Diffusion Policy S vs Full54 MPC, 5.4 limits | 72 | 28 | 23 | 16 / 11 | 0.442 | +6.9 pp [-8.3, +20.9] |
| Diffusion Policy S vs T0 teacher (privileged) | 72 | 28 | 48 | 4 / 24 | 0.000 | -27.8 pp [-41.7, -13.9] |
| B-newdata MPC, 5.4 limits vs Full54 MPC, 5.4 limits | 72 | 19 | 23 | 7 / 11 | 0.481 | -5.6 pp [-18.1, +6.9] |
| B-newdata MPC, 24 dec. vs B-newdata MPC, 5.4 limits | 72 | 24 | 19 | 7 / 2 | 0.180 | +6.9 pp [-1.4, +15.3] |
| B-combined MPC, 24 dec. vs Full54 MPC, 5.4 limits | 72 | 34 | 23 | 19 / 8 | 0.052 | +15.3 pp [+2.8, +27.8] |
| B-combined MPC, 24 dec. vs B-newdata MPC, 24 dec. | 72 | 34 | 24 | 21 / 11 | 0.110 | +13.9 pp [+1.4, +26.4] |
| B-combined MPC, 24 dec. vs B-combined MPC, 5.4 limits | 72 | 34 | 26 | 8 / 0 | 0.008 | +11.1 pp [+4.2, +18.1] |
| B-final MPC, 24 dec. vs B-combined MPC, 24 dec. | 72 | 37 | 34 | 11 / 8 | 0.648 | +4.2 pp [-6.9, +15.3] |
| B-final MPC, 24 dec. vs Full54 MPC, 5.4 limits | 72 | 37 | 23 | 21 / 7 | 0.013 | +19.4 pp [+5.6, +33.3] |
| Diffusion Policy S vs B-combined MPC, 24 dec. | 72 | 28 | 34 | 9 / 15 | 0.307 | -8.3 pp [-18.1, +1.4] |

Failure classes (scripts/v55/fail55.py; each failed trial in exactly one class, in the order listed):

| Arm | Trials | Successes | physical loss | wrong face | unintended face | precision miss | no progress | other |
|---|---|---|---|---|---|---|---|---|
| T0 teacher (privileged) | 72 | 48 | 0 | 5 | 0 | 7 | 1 | 11 |
| T1 teacher (privileged) | 42 | 34 | 0 | 1 | 0 | 2 | 0 | 5 |
| Full54 MPC, 5.4 limits | 72 | 23 | 8 | 9 | 5 | 7 | 8 | 12 |
| B-newdata MPC, 24 dec. | 72 | 24 | 19 | 4 | 2 | 5 | 8 | 10 |
| B-combined MPC, 24 dec. | 72 | 34 | 10 | 8 | 3 | 4 | 5 | 8 |
| B-final MPC, 24 dec. | 72 | 37 | 11 | 8 | 2 | 3 | 4 | 7 |
| BC control (S data) | 72 | 4 | 3 | 19 | 0 | 5 | 31 | 10 |
| Diffusion Policy S | 72 | 28 | 9 | 11 | 2 | 8 | 9 | 5 |
| Diffusion Policy SR | 72 | 26 | 5 | 17 | 0 | 6 | 8 | 10 |
| Diffusion Policy DA | 72 | 26 | 16 | 8 | 2 | 7 | 4 | 9 |

Offline (held-out Dev55 decisions, scripts/v55/wmoff55.py):

| Model | Refinement rot / pos median (p90) | Face change rot / pos median (p90) | Other rot / pos median | Flip P / R | Loss Brier | Regret mean / median | Top-1 recall | Spearman |
|---|---|---|---|---|---|---|---|---|
| no-motion | 3.4° / 0.8 cm (8.2° / 1.7) | 90.9° / 11.0 cm (105.7° / 16.7) | 12.2° / 5.9 cm | – / 0.0 % | 0.020 | 28.6 / 13.3 | 28 % | – |
| Full54 | 7.5° / 2.7 cm (16.6° / 5.5) | 82.5° / 8.5 cm (102.3° / 18.4) | 12.5° / 3.3 cm | 25.0 / 0.2 % | 0.019 | 17.1 / 3.9 | 55 % | 0.4 |
| Bnew_all | 6.6° / 2.4 cm (14.9° / 4.9) | 80.2° / 8.7 cm (101.4° / 16.6) | 12.0° / 3.6 cm | 71.1 / 15.5 % | 0.020 | 17.0 / 5.1 | 49 % | 0.4 |
| Bcomb2_all | 8.5° / 1.8 cm (25.7° / 5.7) | 84.3° / 8.4 cm (107.5° / 18.4) | 11.5° / 3.0 cm | 41.7 / 30.5 % | 0.019 | 15.5 / 2.8 | 60 % | 0.5 |
| Bfinal (B-combined recipe + aggregation round 1) | 6.9° / 1.6 cm (20.0° / 5.7) | 85.2° / 8.6 cm (106.8° / 18.1) | 10.2° / 2.8 cm | 52.0 / 18.9 % | 0.019 | 14.9 / 2.7 | 59 % | 0.5 |

Held-out groups: 943 decisions from ['results/phase_5_5/eval/dev55'] (tags ['T0', 'T1a', 'T0ext']); candidates per category: refine 2321, face 413, other 8137.

Reading (development panel, not a sealed claim):

1. **Route B**: teacher-collected data alone did not help (B-newdata vs Full54 at 5.4 limits 19 vs 23). Adding the mixture decoder, small-motion precision weight and same-root ranking loss (B-combined) gave the strongest learner: 34/72 vs Full54 23/72 (19 vs 8 discordant, p = 0.052; +15.3 pp, root bootstrap [+2.8, +27.8]), with the best offline ranking (top-1 recall 60 % vs 55 %) and twice B-newdata's face-change recall. B-combined uses the 24-decision protocol (vs its own 5.4-limit run: 8 vs 0 discordant, p = 0.008). B-final (one dynamics-aggregation round added) reached 37/72 (vs B-combined 11 vs 8 discordant, p = 0.65; vs Full54 21 vs 7, p = 0.013).
2. **Route A**: the Diffusion Policy trained on 105 teacher trajectories reached 28/72, between Full54 and B-combined (vs B-combined 9 vs 15 discordant, p = 0.31) and far below the T0 teacher (28 vs 48). Recovery suffixes (SR, 26/72) and one DAgger round (DA, 26/72; 13 vs 13 discordant against SR) did not raise ordinary-start success; DA had the most physical losses (16). The Gaussian-mixture BC control on the same data reached 4/72, so action diffusion, not the data alone, carries Route A.
3. **Repose** remains the learners' weakest task (0–5 of 24) against 16/24 for T1; for the policies the dominant failure is the wrong final support face.

## RecoveryDev55: recovery from disturbed states (development panel)

Disturbed states: on roots 400–423 the T0 teacher executed a labeled sub-optimal, non-lost primitive at decision 1 (simulated stage cost ≥ best + 10); the settled state afterwards is the start. 19 of 24 roots produced such a state (5 had no admissible sub-optimal candidate and are excluded, as registered in mkstarts55). Every controller continues from the saved state with the original goal, the original root as loss reference and the remaining tick budget. Generated by scripts/v55/rec55.py.

| Controller from the disturbed state | Reorientation | Reposition | Repose | Total | Paired vs T0 continuation (arm only / T0 only, p) |
|---|---|---|---|---|---|
| T0 teacher continuation (privileged) | 7/8 | 2/3 | 2/8 | 11/19 | – |
| A_DP_S1 | 1/8 | 0/3 | 0/8 | 1/19 | 0 / 10, p = 0.002 |
| A_DP_SR1 | 3/8 | 3/3 | 0/8 | 6/19 | 1 / 6, p = 0.125 |
| A_DP_DA1 | 3/8 | 2/3 | 0/8 | 5/19 | 0 / 6, p = 0.031 |

Paired, SR vs S on the same 19 disturbed states: 6 vs 1 discordant (exact sign test p = 0.125). Recovery suffixes change behaviour from disturbed states (S 1/19 → SR 6/19, DA 5/19), while ordinary-start Dev55 success was unchanged (S 28, SR 26, DA 26 of 72). No policy recovered a disturbed repose state (0/8), where the teacher itself recovered 2/8. The panel is small; the direction, not significance, is established.

## Sealed comparison (Test55, primary panel = common prefix)

Test55 roots 500–547 × 3 tasks = 144 trials per arm, the predeclared common prefix completed by every arm (DECISIONS D20, D30); same roots and goals for every arm; outcomes were read only after every arm had completed the prefix (06:55). Decision protocols as chosen on Dev55 (D27, D29): Full54 with Phase 5.4 limits, B-combined and B-final with 24 decisions, teachers with 24 decisions. Generated by scripts/v55/test55an.sh from results/phase_5_5/analysis/test55.json.

| Arm | Reorientation | Reposition | Repose | Total | Physical losses |
|---|---|---|---|---|---|
| T1 teacher (privileged) | 43/48 | 48/48 | 33/48 | 124/144 | 1 |
| T0, 24 decisions (privileged) | 42/48 | 46/48 | 28/48 | 116/144 | 2 |
| Full54 MPC, 5.4 limits | 22/48 | 22/48 | 6/48 | 50/144 | 12 |
| B-combined MPC, 24 dec. | 32/48 | 37/48 | 10/48 | 79/144 | 17 |
| B-final MPC, 24 dec. | 32/48 | 35/48 | 10/48 | 77/144 | 18 |
| Diffusion Policy SR | 24/48 | 22/48 | 3/48 | 49/144 | 5 |
| Diffusion Policy DA | 17/48 | 26/48 | 4/48 | 47/144 | 41 |

Paired comparisons (exact sign test on discordant pairs; root-clustered bootstrap over the 48 roots):

| Comparison (A vs B) | Common trials | A | B | A only / B only | Sign test p | Difference, 95 % root bootstrap |
|---|---|---|---|---|---|---|
| T1 teacher (privileged) vs T0, 24 decisions (privileged) | 144 | 124 | 116 | 9 / 1 | 0.021 | +5.6 pp [+1.4, +9.7] |
| B-combined MPC, 24 dec. vs Full54 MPC, 5.4 limits | 144 | 79 | 50 | 41 / 12 | 0.000 | +20.1 pp [+10.4, +29.2] |
| B-final MPC, 24 dec. vs Full54 MPC, 5.4 limits | 144 | 77 | 50 | 39 / 12 | 0.000 | +18.8 pp [+10.4, +27.8] |
| B-final MPC, 24 dec. vs B-combined MPC, 24 dec. | 144 | 77 | 79 | 19 / 21 | 0.875 | -1.4 pp [-9.7, +6.9] |
| Diffusion Policy SR vs Full54 MPC, 5.4 limits | 144 | 49 | 50 | 27 / 28 | 1.000 | -0.7 pp [-10.4, +8.3] |
| Diffusion Policy DA vs Diffusion Policy SR | 144 | 47 | 49 | 22 / 24 | 0.883 | -1.4 pp [-10.4, +7.6] |
| B-final MPC, 24 dec. vs Diffusion Policy SR | 144 | 77 | 49 | 44 / 16 | 0.000 | +19.4 pp [+9.7, +28.5] |
| B-combined MPC, 24 dec. vs Diffusion Policy SR | 144 | 79 | 49 | 48 / 18 | 0.000 | +20.8 pp [+10.4, +30.6] |
| B-final MPC, 24 dec. vs T1 teacher (privileged) | 144 | 77 | 124 | 4 / 51 | 0.000 | -32.6 pp [-41.7, -22.9] |
| Diffusion Policy SR vs T1 teacher (privileged) | 144 | 49 | 124 | 4 / 79 | 0.000 | -52.1 pp [-60.4, -42.4] |
| Full54 MPC, 5.4 limits vs T1 teacher (privileged) | 144 | 50 | 124 | 2 / 76 | 0.000 | -51.4 pp [-59.7, -42.4] |

Failure classes on the same 144 trials per arm (scripts/v55/fail55.py):

| Arm | Trials | Successes | physical loss | wrong face | unintended face | precision miss | no progress | other |
|---|---|---|---|---|---|---|---|---|
| T1 teacher (privileged) | 144 | 124 | 1 | 5 | 0 | 4 | 0 | 10 |
| T0, 24 decisions (privileged) | 144 | 116 | 2 | 5 | 0 | 5 | 1 | 15 |
| Full54 MPC, 5.4 limits | 144 | 50 | 12 | 16 | 3 | 14 | 27 | 22 |
| B-combined MPC, 24 dec. | 144 | 79 | 17 | 9 | 1 | 9 | 14 | 15 |
| B-final MPC, 24 dec. | 144 | 77 | 18 | 10 | 5 | 9 | 11 | 14 |
| Diffusion Policy SR | 144 | 49 | 5 | 34 | 1 | 28 | 13 | 14 |
| Diffusion Policy DA | 144 | 47 | 41 | 15 | 3 | 17 | 12 | 9 |

Gap closure relative to the T1 teacher, (learner − Full54) / (T1 − Full54) = (learner − 50) / (124 − 50): B-combined 0.39, B-final 0.36, Diffusion Policy SR -0.01, Diffusion Policy DA -0.04.

Reading (sealed):

1. **Teacher.** T1 solved 124/144 (repose 33/48); the 24-decision T0 solved 116/144 (repose 28/48); T1 vs T0ext +5.6 pp (9 vs 1 discordant, p = 0.021).
2. **Route B.** The combined dynamics model (mixture decoder + small-motion precision weight + same-root goal-cost ranking, trained on teacher-collected data) solved 79/144 vs Full54's 50/144: +20.1 pp (41 vs 12 discordant, p < 0.001; root bootstrap [+10.4, +29.2]), exceeding PLAN_55 §10.3's +10 pp control target against the rerun Full54, with the qualification that each model runs the decision limit chosen for it on Dev55 rather than one common protocol (Full54 was worse, not better, with 24 decisions on Dev55). It closes 39% of the Full54-to-T1 gap; 80 % of teacher success is not reached (79/124 = 64%). One dynamics-aggregation round (B-final) did not add success (77 vs 79; 19 vs 21 discordant).
3. **Route A.** The Diffusion Policy with recovery suffixes solved 49/144, level with Full54 (27 vs 28 discordant) and 20.8 pp below B-combined (18 vs 48 discordant, p < 0.001). One policy-DAgger round did not add success (47/144) and raised physical losses from 5 to 41. The policies' dominant failures are the wrong final support face (34 for SR) and precision misses (28).
4. **Repose** separates teacher and learners: T1 33/48, best learner 10/48.
5. **Caveats.** The prefix is half of Test55; decision protocols differ by arm as chosen on Dev55 (Full54 performed worse with 24 decisions on Dev55 reorientation); policy arms run uninterrupted, MPC arms restore the simulator state at each decision (Gate 0).

### Secondary panel: all 96 Test55 roots, learners only

The five learner arms continued past the prefix and completed all 96 roots × 3 tasks (288 trials each) by 07:27; the teacher arms were stopped at the prefix for time, so this panel has no teacher row and is secondary. Same roots and goals for every arm; generated from results/phase_5_5/analysis/test55_full_learners.json.

| Arm | Reorientation | Reposition | Repose | Total | Physical losses |
|---|---|---|---|---|---|
| Full54 MPC, 5.4 limits | 41/96 | 43/96 | 9/96 | 93/288 | 31 |
| B-combined MPC, 24 dec. | 62/96 | 74/96 | 19/96 | 155/288 | 27 |
| B-final MPC, 24 dec. | 62/96 | 72/96 | 19/96 | 153/288 | 44 |
| Diffusion Policy SR | 48/96 | 48/96 | 6/96 | 102/288 | 8 |
| Diffusion Policy DA | 36/96 | 51/96 | 6/96 | 93/288 | 79 |

| Comparison (A vs B) | Common trials | A | B | A only / B only | Sign test p | Difference, 95 % root bootstrap |
|---|---|---|---|---|---|---|
| B-combined MPC, 24 dec. vs Full54 MPC, 5.4 limits | 288 | 155 | 93 | 88 / 26 | 0.000 | +21.5 pp [+14.6, +27.8] |
| B-final MPC, 24 dec. vs Full54 MPC, 5.4 limits | 288 | 153 | 93 | 81 / 21 | 0.000 | +20.8 pp [+15.3, +26.4] |
| B-final MPC, 24 dec. vs B-combined MPC, 24 dec. | 288 | 153 | 155 | 40 / 42 | 0.912 | -0.7 pp [-6.2, +5.2] |
| Diffusion Policy SR vs Full54 MPC, 5.4 limits | 288 | 102 | 93 | 56 / 47 | 0.431 | +3.1 pp [-3.5, +9.4] |
| Diffusion Policy DA vs Diffusion Policy SR | 288 | 93 | 102 | 41 / 50 | 0.402 | -3.1 pp [-9.7, +3.1] |
| B-combined MPC, 24 dec. vs Diffusion Policy SR | 288 | 155 | 102 | 88 / 35 | 0.000 | +18.4 pp [+11.5, +25.3] |

The full panel reproduces every prefix conclusion: B-combined +21.5 pp over Full54 (88 vs 26 discordant), the Diffusion Policy SR level with Full54 (+3.1 pp, p = 0.43), no gain from aggregation or policy DAgger, and DAgger's physical losses (79 of 288) far above SR's (8).

