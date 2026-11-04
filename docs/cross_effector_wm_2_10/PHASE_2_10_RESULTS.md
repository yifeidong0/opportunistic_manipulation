# Phase 2.10 results: one world model and planner for reorientation, reposition and repose across objects, held tools and fixtures

Updated 2026-11-04 10:35 CET. **Status: final** (post-hoc 400-tick result and benchmark audit added 10:35). Controller frozen 01:54; official evaluation (2 × 1,440 trials, legacy 1,728) done 05:02; post-hoc runs (paired no-fixture trials, second planner seed, 400-tick budget, improvement round, one iterative official re-run) done 08:44. Run started 2026-11-03 16:54, deadline 10:54. Page: https://claude.ai/artifact/6wGyfn5DYTpQwfpTbB7GXx. Instruction: `PHASE_2_10_CLAUDE.md`. Written for a robotics researcher who has not followed the internal phases. Everything is simulation (ManiSkill 3, CPU PhysX, an xArm7 holding a rigid object as a tool). All numbers come from `results/oplay210/report_numbers.json` (`scripts/v210/report210.py`), `TABLES_210.json`, `FAILURES_210.json` and the run folders named below.

## Verdict

**Both 80 % targets are missed by a wide margin, and the frozen controller is level with the baseline.** On the frozen official matrix the frozen controller ("ours") succeeds in 147/231 in-domain trials (63.6 %) and 688/1,147 out-of-domain trials (60.0 %); the baseline (the Phase 2.9 frozen controller with the same goal interface) reaches 146/229 (63.8 %) and 676/1,160 (58.3 %). Paired on identical trials ours is +1.6 points (95 % cluster bootstrap −1 to +4; 149 trials only ours solves, 128 only the baseline). By task: reposition 406/459 (88.5 %), reorientation 277/456 (60.7 %; turns of 90° 85 %, of 180° 57 %, flips 38 %), repose 152/463 (32.8 %, baseline 29.5 %). The clearest gain is repose with a flip (34/150 against 23/148, +8.2 points [+1, +15]); everything else is within noise. Generalisation costs little: 63.6 % in-domain, 62.8 % with one held-out axis, 57.6 % with two, 55.8 % with an unseen object, unseen tool and unseen fixture layout together. On the unchanged Phase 2.8/2.9 step benchmark ours equals the Phase 2.9 controller (test 493/720 against 489/720; training 730/1,008 against 735/1,008).

After the official run, one post-hoc change (hold: let the object settle once it is within 0.8 × tolerance) raised the official matrix to 860/1,378 (62.4 %; in-domain 64.9 %, OOD 61.9 %) in an iterative re-run, +1.8 points over the frozen controller with no trial lost — a seen-test-set result, reported separately. The development gain that selected the frozen controller (+6.2 points [+2, +10] on 321 paired trials) did not replicate: picking the best of about 15 variants on a 360-trial panel overstated it. The world models trained on more and more diverse play predict both position and orientation better (combined error 0.951 against 1.113 for the Phase 2.8 model, tip onsets detected 66 % against 45 %), and a privileged planner that ranks the same proposals by simulation is only about one trial better on 48 development trials. So the remaining gap to 80 % lies in the proposals, their execution and the 300-tick budget, not in prediction or ranking. Event-structured world models, ensemble-aggregation changes, rotation-first planning, CEM refinement, more proposals and uncertainty-, novelty- or transfer-guided play did not help.

## Question and hypotheses

Can one geometry-conditioned world model (WM) with goal-conditioned model-predictive control (MPC), trained only from goal-free play, reorient, move and pose objects it has never seen, with held tools it has never seen, next to 0–2 passive fixtures in layouts it has never seen, without task-, object-, tool- or fixture-specific scripts? Sub-questions: **RQ1** generalisation along each held-out axis and jointly; **RQ2** whether uncertainty-, novelty- or transfer-guided play is more data-efficient than uniform play; **RQ3** whether an event-structured WM predicts tips and settling better and ranks actions better; **RQ4** whether goal-agnostic contact proposals and refinement beat the inherited arc-biased proposals; **RQ5** whether fixtures can be told apart as help or obstruction.

## Method

### Frozen controller (`FROZEN_210.json`) and baseline

| Part | Ours (frozen Phase 2.10) | Baseline: Phase 2.9 frozen + goal interface |
|---|---|---|
| Observation | object pose and twist, tool pose and twist, joint positions (kinematic feasibility only), object and tool convex hulls, fixture boxes, goal | same |
| Goal | one masked goal: orientation, planar centre-of-mass position, or both; error = rotation (deg) + 600 deg/m × position (5 cm ≙ 30°) | same, added to both of its scores |
| World model (tick by tick, 7-member ensemble) | **c5w**: the Phase 2.8 model fine-tuned in three stages on 5.2M ticks of play with the 10 training tools in scenes with 0–3 fixtures (Phase 2.8, 2.9 and 2.10 play), last stage with support-change windows weighted 2× | Phase 2.8 model `a` (0.84M ticks, 8 tools, one step) |
| Outcome model (whole push) | Phase 2.8 `p`, 25 % of the score | same |
| Proposals (24 scored) | geometric samples ranked by how well the push's quasi-static planar twist (force, and moment about the centre of mass) matches the required translation and rotation; rotation-following arcs at full share when the gravity direction must change, half for turns about the vertical, none for position-only goals; straight pushes along the required displacement | 70 % arcs and rising pushes, torque-ranked samples, straight pushes for position |
| Feasibility | arm inverse kinematics along the path; the held tool's body swept along the whole path must stay out of every fixture box | inverse kinematics; pre-contact pose and free travel only |
| Execution | closed-loop intention, median force reflex at 45 N, safety stop at 80 N, retry, 300 control ticks | same |

No input carries an object or tool name, a task class or simulator contact impulses.

### Benchmark (frozen before any experiment: `SPLITS_210.json`, `MANIFEST_official.json`)

- Tasks: **reorientation** (turn 90° or 180° about the vertical, or flip onto another stable face; ≤ 30°), **reposition** (move the centre of mass 10–18 cm; ≤ 5 cm), **repose** (a turn or flip plus an 8–15 cm move). Success: every masked part within tolerance, supported and at rest (|v| < 2 cm/s, |ω| < 0.3 rad/s) for 3 consecutive ticks after the first robot contact, within 300 ticks.
- Held-out axes: 21 training / 15 test objects (Phase 2.8 split; the test objects were evaluated in earlier phases), 10 training / 4 never-seen held tools (large clamp and knife: unseen instances of training families; scissors and toy airplane: unseen categories), fixture layouts 600 training / 100 in-domain validation / 200 OOD from reserved bins no play ever produced (every box turned 35–45° from facing the object, walls 1.3–1.5× and steps 0.6–0.7× the object's height).
- Matrix: target × tool × fixtures (none / in-domain / OOD) × task = 36 cells × 40 trials. In-domain aggregate: training object and tool with no or in-domain fixtures; OOD aggregate: every cell with a held-out axis. One validity rule was corrected before any official trial (DECISIONS 12).

## Official results (locked)

| | Ours | Baseline | Paired difference, points [95 % CI] (only ours / only baseline) |
|---|---|---|---|
| All 1,440 trials | 835/1,378 (60.6 %) | 822/1,389 (59.2 %) | +1.6 [−1, +4] (149 / 128) |
| In-domain | 147/231 (63.6 %) | 146/229 (63.8 %) | +0.9 [−3, +5] (17 / 15) |
| Out-of-domain | 688/1,147 (60.0 %) | 676/1,160 (58.3 %) | +1.7 [−1, +5] (132 / 113) |
| One held-out axis | 359/572 (62.8 %) | 339/581 (58.4 %) | +5.0 [+1, +9] (76 / 48) |
| Two held-out axes | 266/462 (57.6 %) | 273/463 (59.0 %) | −2.0 [−5, +1] (43 / 52) |
| Unseen object + tool + fixture layout | 63/113 (55.8 %) | 64/116 (55.2 %) | 0.0 [−11, +10] (13 / 13) |
| Test objects | 402/695 (57.8 %) | 399/696 (57.3 %) | +0.6 [−3, +4] |
| Test tools | 403/681 (59.2 %) | 403/694 (58.1 %) | +0.6 [−3, +4] |
| No fixture / in-domain / OOD fixture layouts | 295/460, 265/459, 275/459 | 295/465, 252/459, 275/465 | +0.7, +3.6, +0.4 |

By task (valid trials; invalid starts are excluded from both sides and reported in `report_numbers.json`, 62 for ours and 51 for the baseline of 1,440 — the drift test before first contact depends on the controller's approach time):

| Task | In-domain ours / baseline | OOD ours / baseline | Triple OOD ours / baseline |
|---|---|---|---|
| Reorientation | 53/76 / 53/75 | 224/380 / 230/389 | 23/38 / 27/40 |
| Reposition | 66/77 / 69/78 | 340/382 / 334/386 | 33/39 / 30/39 |
| Repose | 28/78 / 24/76 | 124/385 / 112/385 | 7/36 / 7/37 |

| Goal kind (all cells) | Ours | Baseline | Paired, points [CI] (only ours / only baseline) |
|---|---|---|---|
| Reorientation, turn 90° | 137/161 | 139/164 | −1.3 [−7, +4] (11 / 13) |
| Reorientation, turn 180° | 85/149 | 88/149 | −2.8 [−12, +6] (21 / 25) |
| Reorientation, flip | 55/146 | 56/151 | +2.1 [−5, +8] (13 / 10) |
| Repose, turn 90° | 85/160 | 78/163 | +5.1 [−4, +15] (31 / 23) |
| Repose, turn 180° | 33/153 | 35/150 | −3.4 [−11, +5] (18 / 23) |
| Repose, flip | 34/150 | 23/148 | **+8.2 [+1, +15]** (18 / 6) |

Secondary gates (ours): 434 trials also within 15° / 3 cm; 740 held success with the tool off the object.

## Phase 2.8/2.9 step benchmark (Panel A, unchanged cells and gate)

| | Test objects (15) | Training objects (21) | Paired with the Phase 2.9 frozen controller |
|---|---|---|---|
| Ours (frozen 2.10) | 493/720 (68.5 %): yaw 90 201/240, yaw 180 168/240, reorient 124/240 | 730/1,008 (72.4 %) | test −0.1 [−4, +3] (68 / 69); training −0.2 [−3, +3] (85 / 87) |
| Phase 2.9 frozen (= baseline on rotation goals) | 489/720 | 735/1,008 | |
| Phase 2.8 | 501/720 | 757/1,008 | |
| Privileged: simulator dynamics + MPC (Phase 2.8 run) | 602/720 | – | |

The Phase 2.9 test reorient subset (114/240) becomes 124/240; within noise.

## How the frozen controller was chosen (development panel only)

360 trials on training objects at held-out starts and 3 development objects, training tools and training fixture layouts; every variant paired with the baseline on identical trials (`results/oplay210/dev_summary.json`; decisions 9–32).

| Variant | Paired trials | Variant / baseline successes | Only variant / only baseline | Points [95 % CI] |
|---|---|---|---|---|
| **c5wtw = frozen**: world model c5w + twist proposals + goal-geometry mix + fixture sweep | 321 | 222 / 202 | 42 / 22 | **+6.2 [+2, +10]** |
| c3tw: world model c3 + the same planner change | 325 | 213 / 203 | 41 / 31 | +3.1 [−2, +8] |
| c3twc: c3tw + CEM refinement | 324 | 212 / 202 | 35 / 25 | +3.1 [−1, +7] |
| c5w alone (planner of the baseline) | 328 | 216 / 206 | 32 / 22 | +3.0 [−1, +7] |
| twmf: planner change on the baseline's models | 318 | 211 / 203 | 37 / 29 | +2.5 [−3, +8] |
| c5wtwc: c5wtw + CEM | 319 | 207 / 199 | 35 / 27 | +2.5 [−3, +8] |
| c3: world model fine-tuned on 4.6M ticks | 322 | 211 / 205 | 30 / 24 | +1.9 [−3, +6] |
| c4: c3 + Phase 2.10 play | 326 | 212 / 206 | 33 / 27 | +1.8 [−4, +7] |
| c3mean: c3 + risk-neutral ensemble aggregation | 289 | 195 / 190 | 31 / 26 | +1.7 [−4, +7] |
| c3tf: c3 + twist proposals + sweep, no goal-geometry mix | 330 | 207 / 204 | 35 / 32 | +0.9 [−4, +6] |
| mean: risk-neutral aggregation | 327 | 202 / 206 | 14 / 18 | −1.2 [−4, +2] |
| e3: c3 + event auxiliary heads | 307 | 192 / 197 | 25 / 30 | −1.6 [−7, +3] |
| c3seq: rotation first for joint goals (stopped) | 74 | 16 / 27 | 4 / 15 | −14.9 [−27, −3] |
| hold: stop inside 0.8 × tolerance (stopped) | 192 | 130 / 129 | 1 / 0 | +0.5 |
| c3cem, c3k48 (partial, reorientation only) | 114 | 85 / 77, 80 / 79 | | +7.0, +0.9 |

Every candidate also had to pass a legacy guard (112 step-benchmark trials of training objects at held-out starts): c5wtw 83/111 = baseline 83/111. **Lesson:** on a 360-trial panel the confidence interval of a paired difference is about ±5 points, and the best of 15 candidates is expected to look 4–6 points better than it is. The frozen controller's development gain shrank from +6.2 to +1.6 points on the official matrix. A development panel several times larger, or a second untouched selection panel, is needed before claiming a gain of this size.

## World models (RQ3), judged on position and orientation together

Free-running error after 30 ticks on 3 development objects no model trained on (878 rollouts, 421 reach 30 ticks; `results/oplay210/wm_err/dev_objects*.json`). Rotation deg / COM position cm / combined rot/30° + pos/5 cm for all rollouts; combined error by what really happened:

| Model | All | Stayed (165) | Slid (137) | Fell back (48) | Tipped (71) | Fixture contact (65) | Tip onsets detected |
|---|---|---|---|---|---|---|---|
| no motion | 25.8 / 2.69 / 1.397 | 0.316 | 1.333 | 1.430 | 4.009 | 2.230 | – |
| Phase 2.8 `a` (baseline) | 21.5 / 1.99 / 1.113 | 0.544 | 1.052 | 1.330 | 2.407 | 1.512 | 45 % |
| Phase 2.9 `wf` | 20.2 / 1.78 / 1.027 | 0.520 | 1.038 | 1.393 | 1.937 | 1.360 | 82 % |
| c3 (continuous) | 19.8 / 1.65 / 0.991 | 0.433 | 0.965 | 1.322 | 2.117 | 1.368 | 48 % |
| e3 (c3 + event heads) | 19.6 / 1.67 / 0.988 | 0.445 | 0.959 | 1.328 | 2.077 | 1.369 | 48 % |
| c4 | 19.8 / 1.63 / 0.984 | 0.421 | 0.947 | 1.305 | 2.143 | 1.342 | 50 % |
| **c5w (frozen)** | 18.6 / 1.65 / 0.951 | 0.436 | 0.959 | 1.348 | 1.866 | 1.313 | 66 % |
| c6w (more tip weight) | 18.7 / 1.66 / 0.957 | 0.462 | 0.959 | 1.370 | 1.824 | 1.329 | 70 % |

**RQ3 answer: no.** Event auxiliary heads (slide, pivot, tip within 15 ticks, impact, settle, rest; multi-label, from kinematics) changed nothing against their matched continuous twin, offline (0.988 against 0.991) or in closed loop (−1.6 points). The 2.10 models predict better because of more and more diverse play and a moderate tip weighting (2×); heavier weighting (3×, Phase 2.9's 4–10×) trades non-tip accuracy. Better prediction lifted closed-loop success by at most about 2–3 points on development trials and not measurably on the official matrix.

## Planner: coverage, ranking and a privileged bound (RQ4)

- Shadow suite (319 decision sets of the baseline on 119 development trials, every candidate executed in the simulator from the saved state; `results/oplay210/shadow/s1_full.json`): only 26 % of sets contain a candidate that ends within tolerance after one primitive (repose 18 of 179). Top-1 within tolerance on those / mean regret (deg-equivalent): baseline 45/83 / 23.5; c3 49/83 / 20.5; c4 50/83 / 19.7; c3 + risk-neutral 53/83 / 20.5; risk-neutral alone 50/83 / 22.1; e3 49/83 / 21.4. The offline gain of risk-neutral aggregation did not appear in closed loop.
- Privileged bound (PRIVILEGED, not deployable): a planner that ranks the c3tw proposal set by executing every proposal in the simulator solves 28 of 48 valid development trials; on the same trials c3tw and c5wtwc solve 27, the baseline 21.
- **RQ4 answer:** twist-ranked, goal-geometry-mixed proposals with the fixture sweep help joint goals (development repose +7.9; official repose with a flip +8.2) and remove "no progress" failures in fixture scenes (4 against 20 official), but add near misses and losses; CEM refinement and 48 proposals were within noise. With learned ranking about one trial below simulator ranking, better ranking alone cannot reach 80 %: almost every failure ends at the 300-tick limit with partial progress.

## Exploration at equal interaction budgets (RQ2)

Adaptation tool: the adjustable wrench (a training tool the base world model never saw). Four strategies — A uniform, B ensemble disagreement, C + novelty of predicted effects and contact transitions, D + a cross-tool contact-effect transfer library (61,481 events of 8 other tools) — on 11 training objects × 15k simulated ticks each (all labelled counterfactual rollouts counted); fine-tunes from the same base for the same number of steps at 0 / 27.5k / 82.5k / 165k ticks. World-model error on a fixed uniform wrench validation set (combined, 30 ticks; 74 rollouts): zero-budget control 0.850; A 0.764 / 0.764 / 0.751; B 0.781 / 0.779 / 0.748; C 0.786 / 0.766 / 0.757; D 0.782 / 0.768 / 0.754. Closed loop on 144 wrench trials, paired with the baseline: control +0.8, A +3.2, B +1.6, C +3.2, D 0.0 points (intervals about ±6).

**RQ2 answer: no measurable advantage.** Play with the new tool lowers prediction error by about 10 %, most of it within the first 27.5k ticks; no strategy beat uniform play, the transfer library added nothing, and none of it changed closed-loop success. Caveats: one collection seed, a uniform validation set (favours A), 13 tipped validation rollouts.

## Fixtures (RQ5)

Official success by fixture count (ours / baseline): 0 boxes 295/460 / 295/465; 1 box 270/454 / 274/460; 2 boxes 270/464 / 253/464 (+3.6 points [−1, +8]). On development trials with the boxes removed (same objects, tools, starts and goals), fixtures obstructed the baseline more often than they helped (DECISIONS 30; 38 pairs: helped 1, obstructed 6). The fixture sweep removes the stuck cases (no progress 4 against 20). Paired no-fixture runs (post hoc, the same 887 valid official trials of ours with the boxes removed; `MANIFEST_official_nofix.json`): **522 successes with the fixtures against 594 without, −8.1 points [−11, −5]; fixtures helped in 62 trials and obstructed in 134.** By task: reorientation −10.7 [−17, −5] (21 helped / 52 obstructed), reposition −3.7 [−9, +2] (19 / 30), repose −10.1 [−15, −5] (22 / 52); flip goals −10.3 [−19, −3] (13 / 32). By layout: in-domain −10.5, OOD −5.8; one box −6.4, two boxes −9.8; scenes with a block −12.9, with a wall −8.2, with a step −6.5, with a rail −9.2.

**RQ5 answer: no.** The controller avoids hitting fixtures with the tool (no-progress failures 4 against 20 for the baseline) but does not use them; a passive box costs about 8 points on identical tasks, two boxes about 10, and boxes help only in about one trial in fourteen. Recognising a fixture as a pivot or support needs proposals that aim at fixture contact and a world model trained on outcomes where fixtures help.

## Failures (official, first matching class; `FAILURES_210.json`, `PHASE_2_10_FAILURES.md`)

| Class | Ours | Baseline |
|---|---|---|
| Success | 835 | 822 |
| Turn knocked over (support had to stay, object tipped) | 146 | 146 |
| Flip never tipped | 98 | 115 |
| Tipped to the wrong pose | 75 | 82 |
| Close but not held (within tolerance at some point, never 3 ticks at rest) | 50 | 29 |
| Position not reached (orientation fine) | 35 | 38 |
| Object lost / safety stop | 34 / 21 | 22 / 24 |
| No progress | 4 | 20 |
| Other | 79 | 88 |
| Invalid start | 62 | 51 |

Owner hypotheses: (1) turns about the vertical that tip the object (146, both) — the planner's proposals for turns are lever pushes high on tall objects; a support-preserving proposal filter was tried in Phase 2.8 without gain; (2) flips that never tip or tip wrong (173) — coverage: one-step flip proposals rarely exist (shadow suite); (3) time: nearly every failure ends at 300 ticks with partial progress.

## Stability and post-hoc runs (labelled post hoc, not official)

All on the 360-trial development panel unless stated, run after the official evaluation, paired with the frozen controller's development runs (seed 0, 300 ticks).

| Run | Paired trials | Run / frozen successes | Only run / only frozen | Points [95 % CI] | By task (run / frozen): reorientation, reposition, repose |
|---|---|---|---|---|---|
| **Second planner seed** (same controller) | 309 | 198 / 217 | 18 / 37 | **−6.1 [−10, −2]** | 66/75, 95/98, 37/44 |
| **400-tick budget** (instead of 300) | 326 | 244 / 229 | 15 / 0 | **+4.6 [+3, +7]** | 87/81, 104/104, 53/44 |
| Hold: stop inside 0.8 × tolerance | 331 | 236 / 231 | 5 / 0 | +1.5 [0, +3] | 83/81, 106/104, 47/46 |
| Tilt guard in the world-model score | 329 | 229 / 230 | 8 / 9 | −0.3 [−3, +2] | 77/81, 104/103, 48/46 |
| Keep-support filter (stopped) | 228 | – | 9 / 16 | −3.1 [−7, +1] | |
| Keep support + hold (stopped) | 226 | – | 10 / 15 | −2.2 [−7, +2] | |
| Faster contact legs (stopped) | 72 | – | 0 / 6 | −8.3 [−14, −3] | |

- **Stability:** changing only the planner's random seed changes the outcome of 55 of 309 development trials (18 %) and moves the success count by 19. The frozen controller's selection-day result (seed 0) was on the lucky side: this run-to-run noise, plus choosing among about 15 variants, explains the official +1.6 against the development +6.2.
- **Time budget:** 100 more ticks add 15 successes and lose none, most of them on repose (53 against 44 of 102): many failures are slow, not wrong. The official benchmark keeps 300 ticks (instruction); this is a sensitivity result.
- **Targeted fixes** for the two largest failure classes (keep support and tilt guard against turns that knock the object over; faster legs against the tick limit) did not help; hold helps slightly and never hurt a paired trial.

### Iterative official re-run (post hoc, seen test matrix)

On the user's request to improve with the remaining time, the one candidate that never lost a paired development trial — **hold** (stop acting once every goal part is within 0.8 × tolerance and let the object settle; DECISIONS 37) — was run once on the official matrix from the frozen snapshot (`results/oplay210/iterative_hold.json`). Because the official matrix had been seen, this is an **iterative result, not an independent test**; the frozen official result above stands.

| | Ours + hold (iterative) | Ours (frozen, official) | Baseline |
|---|---|---|---|
| All | 860/1,378 (62.4 %) | 835/1,378 (60.6 %) | 822/1,389 (59.2 %) |
| In-domain | 150/231 (64.9 %) | 147/231 (63.6 %) | 146/229 (63.8 %) |
| Out-of-domain | 710/1,147 (61.9 %) | 688/1,147 (60.0 %) | 676/1,160 (58.3 %) |
| Unseen object + tool + fixture layout | 65/113 (57.5 %) | 63/113 (55.8 %) | 64/116 (55.2 %) |
| Reorientation / reposition / repose | 282/456, 415/459, 163/463 | 277/456, 406/459, 152/463 | 283/464, 403/464, 136/461 |

Paired with the frozen controller on all 1,378 valid trials: +1.8 points [+1.2, +2.5], 25 trials only hold solves and none only the frozen controller (hold changes a trial only once the goal is nearly reached). Paired with the baseline: +3.3 points [+1, +6] (160 / 115). The gain is real but small and still 15–18 points short of the 80 % targets.

**Time budget on the official matrix (post hoc, 10:14; DECISIONS 41).** The same ours + hold with 400 instead of 300 control ticks: **923/1,378 (67.0 %, 95 % 64.5–69.4)**, 63 trials gained and none lost; reorientation 301/456, reposition 428/459, repose 194/463. Every trial's first 300 ticks reproduced the 300-tick run exactly. Success by tick: 100 → 35.1 %, 200 → 53.8 %, 300 → 62.4 %, 350 → 65.1 %, 400 → 67.0 %, still rising. A sensitivity result on a seen matrix; the benchmark keeps 300 ticks.

**Benchmark audit (10:30; DECISIONS 42).** Of the 640 official position goals with fixtures, the goal footprint overlaps a box in 10 (the v1 clearance test checked only hull vertices), the straight path from start to goal cuts into a box in 85 (ours 37/85, 44 %), and the goal lies close to a box in 134 (82/134, 61 %); the 384 clear ones give 236/384 (61 %). The numbers above are on this v1 matrix as frozen. A corrected matrix (`MANIFEST_official_v2.json`: goals on free table, clear of every box by max(4 cm, 0.25 × object extent), with an unobstructed straight path) is generated; it has not been evaluated.

## Videos (on the page)

- Overall: 3 × 3 mosaics of counted official trials for ours and for the baseline (rows: task; columns: training objects and tools / an unseen object or tool / unseen object, tool and fixture layout; 15 successes then 5 failures per panel by a fixed rule, white between episodes, 2× speed).
- The 2 × 3 panel: one counted official trial per task, clean and with simulated contact forces and a force timeline (selection rules fixed before the official run).
- Same-trial reels per task: ours left, baseline right (trials only ours solved, only the baseline solved, both).
- Planner at work for ours and the baseline on one official trial, shown only because the recorded re-runs reproduced the counted outcomes and action counts.
- World model against the simulator: Phase 2.8 `a` and the frozen c5w on the same rollouts (Phase 2.9 style); play of the exploration arms.

All closed-loop videos replay the logged joint and object states of counted trials exactly; nothing is re-simulated.

## Limits

- Simulation only; convex-hull collisions; estimated friction and mass; forces are simulator contact impulses converted to newtons, not a sensor.
- The 15 test objects were evaluated in Phases 2.8 and 2.9. Genuinely new held-out axes: the 4 tools and the OOD fixture layouts (parametric: angles and heights, not new compositions).
- The development panel (360 trials) is too small for selecting among many variants (see the lesson above).
- RQ2: one data-collection seed, uniform validation set.
- Novelty against recent literature was not re-checked in this phase.

## Next steps, by expected information

1. **Time and proposal budget, not ranking.** The privileged bound shows ranking is nearly saturated on these proposals. Measure how success scales with the tick budget (post-hoc 400-tick run) and design multi-contact primitives for the dominant failures (turns that tip tall objects; flips that never tip), judged on the shadow suite's coverage first.
2. **Larger selection panels.** Use at least 1,000 paired development trials (or two independent panels) before freezing a variant with a 3–6 point effect.
3. **Fixtures as affordances.** The planner now avoids fixtures; using them (pivot against a wall, slide along a rail) needs proposals that target fixture contact and a world model trained on outcomes where fixtures help — the RQ5 pairs show where that would pay.

## Reproduction

`PHASE_2_10_HANDOFF.md` (resume, evaluation, tables, videos). Tests: `python -m pytest tests/test_phase210.py` (6 pass). Numbers: `python scripts/v210/report210.py`, `scripts/v210/tables210.py`, `scripts/v210/failures_report.py`; page `scripts/v210/page210.py` + `scripts/v210/assets210.sh`.

## Delivery checklist

1. Two-minute read: Verdict. 2. Novelty and limits: Method and Limits (pipeline shape not new; literature not re-checked). 3. Records: every number from `report_numbers.json`, `TABLES_210.json`, `FAILURES_210.json`, run folders; denominators shown; test set reused for objects, new for tools and fixture layouts. 4. Failures and unsuccessful variants: Failures, development table, `DECISIONS_210.md`. 5. Tests: `tests/test_phase210.py`; resumable jobs, rebuilt from disk. 6. Videos: exact replays of counted trials, rules fixed before the official run. 7. Next experiments ranked above. 8. Handoff: `PHASE_2_10_HANDOFF.md`.
