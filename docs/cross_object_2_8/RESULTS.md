# Phase 2.8 results: general objects

Written for a robotics PhD student deciding what to implement, what to stop and what could become a contribution. All numbers are measured in simulation on the frozen benchmark, read from finished cells. Page: https://claude.ai/artifact/QTjhE68M2VAEtU4GG177EQ

## 1. Executive verdict

**The direction is promising, and the 75 % stop target is not reached on the frozen evaluation so far.** Final evaluation, finished cells: training objects 399/699 (57 %, 95 % CI 53-61 %), OOD objects 72/120 (60 %, 95 % CI 51-68 %). Plan targets: 70 % on training objects (not met), 60 % on OOD objects (met). Same trials, Phase 2.7 hybrid on training objects: 144/360 (40 %, 95 % CI 35-45 %); difference +17 points.

- **Biggest novelty threat:** contact-mode planners (HiDex, CMGMP) and large point-flow world models (PointWorld) already cover contact-rich planning and cross-embodiment prediction. What this phase adds is held-object tools across unseen target objects from play data, and that claim rests on the sealed row above.
- **Main implementation risk:** ranking. Simulator ranking on the dev suite gives 56/72 (78 %, 95 % CI 67-86 %), the combined learned ranker 52/72 (72 %, 95 % CI 61-81 %). The remaining gap is model quality, since a 1.5 mm path offset changes the outcome by only about 4 deg.
- **Caveat on the night:** the session stopped at 23:58 and the machine sat idle from 00:56 to 05:53. The final configuration was frozen at 06:12 instead of the planned 01:00.

## 2. Research question

Hypothesis: a planner that ranks generic contact primitives with models trained from play on 15 objects reaches at least 60 % success on 5 unseen (OOD) objects and at least 70 % on training objects, with no object, tool or goal-class rule. It fails if the sealed rate stays within noise of the Phase 2.7 hybrid.

The broader vision (translating dexterous demonstrations into contact strategies a simple robot can execute) is not tested here.

## 3. Current evidence

### Demonstrated (measured)

| run | success | 95 % CI | held | yaw 90 | yaw 180 | reorient | invalid | lost |
|---|---|---|---|---|---|---|---|---|
| final b0 train | 144/360 (40 %) | 35-45 % | 112 | 72/120 | 39/120 | 33/120 | 51 | 49 |
| final b0 sealed | 43/120 (36 %) | 28-45 % | 41 | 18/40 | 10/40 | 15/40 | 15 | 23 |
| final ours train | 399/699 (57 %) | 53-61 % | 329 | 169/233 | 116/233 | 114/233 | 65 | 69 |
| final ours sealed | 72/120 (60 %) | 51-68 % | 67 | 28/40 | 23/40 | 21/40 | 8 | 15 |
| dev f_a_wm_old_proposals | 38/72 (53 %) | 41-64 % | 32 | 20/24 | 8/24 | 10/24 | 8 | 9 |
| dev f_b0_27_cube | 30/72 (42 %) | 31-53 % | 24 | 14/24 | 6/24 | 10/24 | 18 | 11 |
| dev f_b1_27_retrained | 33/72 (46 %) | 35-57 % | 25 | 15/24 | 6/24 | 12/24 | 1 | 6 |
| dev f_c_retrieval_only | 19/72 (26 %) | 18-38 % | 14 | 10/24 | 1/24 | 8/24 | 11 | 8 |
| dev f_d_wm_new_proposals | 46/72 (64 %) | 52-74 % | 39 | 22/24 | 11/24 | 13/24 | 5 | 6 |
| dev f_e_random_rank | 20/72 (28 %) | 19-39 % | 18 | 8/24 | 3/24 | 9/24 | 11 | 9 |
| dev f_s_oracle | 56/72 (78 %) | 67-86 % | 48 | 23/24 | 15/24 | 18/24 | 4 | 5 |


Dev suite: 72 trials on 6 training objects, apple and fork, 2 starts, 3 goals. With n = 72 a gap under about 15 points is within noise.

| Dev row | Success |
|---|---|
| Simulator ranking, new contacts (upper bound, privileged) | 56/72 (78 %, 95 % CI 67-86 %) |
| OURS: outcome model + W28-S ranking, memory, new contacts | 52/72 (72 %, 95 % CI 61-81 %) |
| W28-S ranking, memory, new contacts | 49/72 (68 %, 95 % CI 57-78 %) |
| W28-S ranking, new contacts | 46/72 (64 %, 95 % CI 52-74 %) |
| Outcome model ranking, memory, new contacts | 45/72 (62 %, 95 % CI 51-73 %) |
| W28-S ranking, old proposals | 38/72 (53 %, 95 % CI 41-64 %) |
| Phase 2.7 hybrid retrained on 2.8 play | 33/72 (46 %, 95 % CI 35-57 %) |
| Phase 2.7 hybrid, cube library and model | 30/72 (42 %, 95 % CI 31-53 %) |
| Random choice among new contacts | 20/72 (28 %, 95 % CI 19-39 %) |
| Library retrieval only | 19/72 (26 %, 95 % CI 18-38 %) |

World model W28-S on 995,869 play ticks, mean open-loop rotation error at 1, 5, 15 steps: all windows 1.53, 5.27, 13.80 deg; object stays still 2.10, 7.14, 14.78 deg; contact windows 2.12, 6.96, 14.26 deg. The plan's aspiration was 1-1.5, 5 and 10-12 deg: met at 1 step (all windows, about), near at 5, missed at 15.

Outcome model on 50,591 primitives, three held-out training objects: decision regret 23.0 deg against 31.1 for random choice; moved accuracy 0.81.

### Failed

See FAILURES.md. Closed-loop arc servo, slower contact speed, tilt-weighted error, depth-2 chaining, library candidates with their predicted bonus, quasi-static model input, tree boosting and listwise loss gave no gain.

### Uncertain

- Whether the held rate is the fairer headline: some tilt successes pass through the goal and leave it within the 12-tick hold. Both numbers are in the table.
- Differences between dev rows under 15 points.
- Rolling cups: PhysX has no rolling resistance, so these cells may say more about the simulator than about the method.
- Inference, not measured: the 42 % stalled play ticks of Phase 2.7 are probably linked to the IK freeze.

## 4. Related work

Citations are carried over from the verified surveys in `docs/oct29/related_work.md` and `docs/cross_effector_wm_2_2/RELATED_WORK_CROSS_EMBODIMENT.md`. Overlap and limitation columns are author inference.

| Paper | Year | Method | Overlap | Limitation relative to this work |
|---|---|---|---|---|
| [Hierarchical Contact Exploration (HiDex)](https://arxiv.org/abs/2307.00383) | 2024 | MCTS over object motion, environment contacts and robot contacts | Plans which contact does what | Needs a known model and search per task; no learning across objects |
| [Global Planning via Local Smoothing of Quasi-dynamic Contact Models](https://arxiv.org/abs/2206.10787) | 2023 | Smoothed contact model in a sampling planner | Quasi-static reasoning | Model given; our quasi-static test did not improve ranking |
| [Learning to Grasp the Ungraspable](https://arxiv.org/abs/2211.01500) | 2022 | Model-free RL, gripper pushes object against a wall | Environment as a pivot, parallel gripper | One task family, no held tools |
| [One-Shot Transfer of Long-Horizon Extrinsic Manipulation](https://arxiv.org/abs/2404.07468) | 2024 | Demonstrated primitive sequence, contact retargeting | Fixture use across objects | Needs a demonstration; we use play |
| [Scaling Cross-Embodiment World Models](https://arxiv.org/abs/2511.01177) | 2025 | Hands as particles, graph world model + MPC | Set-based geometry, MPC | Hands, not held objects as tools |
| [PointWorld](https://arxiv.org/abs/2601.03782) | 2026 | 3D point-flow forecasting, about 2M trajectories | Geometry-conditioned prediction used in MPC | Far more data; different task set |
| [XEWorld](https://arxiv.org/abs/2608.05799) | 2026 | Action representations for unseen embodiments | Why numeric actions fail across bodies | Video models, no contact primitive layer |

## 5. Alternative methods

| Approach | Cost | Measured value | Expected value next |
|---|---|---|---|
| Combined learned ranking (current) | Built | Best learned dev row | Moderate: more varied play after the IK fix |
| Simulator ranking with light perturbation | Low | Best dev row, privileged | Useful baseline; a deployment needs a calibrated simulator |
| Tick-level world model alone | Built | Close to combined on yaw | Low unless the 15-step error falls |
| Primitive outcome model alone | Built | Flat learning curve from 6k to 50k primitives | Low with the same inputs |
| Explicit yaw, approach, tip subgoals through a pose graph | About a day | Not run | High for flat objects; handwritten, so it must stay a labelled variant |

## 6. Recommended direction

1. Keep the combined ranker and the new contact primitives as the method.
2. Recollect play with the IK fix and rising pushes, then retrain W28-S: the current model has never seen rising pushes, since play ended before they existed.
3. Treat flat-object tilts as the next research problem: compare learned chaining with a labelled pose-graph variant.
4. Decide what rolling objects mean for the benchmark before tuning further. Reasons: they are the largest failure class and they depend on a simulator property.

Success criteria: 75 % on training objects and 60 % on OOD objects, on a new unseen set.

## 7. Decisive experiments

| Experiment | Baseline | Control | Metric | Go / no-go |
|---|---|---|---|---|
| Retrain W28-S on play with rising pushes | Frozen 2.8 | Same dev trials | Reorient success, held rate | Go if at least 15 points on reorient at n = 72 |
| Pose-graph subgoals, labelled variant | Frozen 2.8 | Without subgoals | Flat-object reorient | Go if flat objects exceed 50 % |
| Rolling resistance in the simulator | Frozen physics | Same trials | Cups success | Only if declared before a new OOD run |
| Thin-tool contact sampling | Frozen 2.8 | Apple row | Fork success | Go if the fork gap falls below 10 points |

## 8. Action plan

Do next: the first two experiments, then a new unseen object set. The OOD objects of this phase have had their one evaluation.

Do not build yet: larger candidate pools, deeper chaining over the current models, closed-loop arc servo, or more outcome-model capacity. Each was measured without gain.

## 9. Final quality check

1. Research decision in two minutes: sections 1 and 6.
2. Novelty against the closest papers: section 1 and the matrix in section 4.
3. Next three experiments: section 7.
4. Failures and caveats: section 3, FAILURES.md and CORRECTIONS_TO_EARLIER_PHASES.md.
5. Reasons and criteria: sections 6 and 7.

Frozen configuration: `FROZEN.json`, selected from dev runs only: g_ens_pom_wm 0.72, g5_ens_h60 0.65, g3_h60 0.62, g_d_wm_mem 0.68, g_o_ours 0.62.
