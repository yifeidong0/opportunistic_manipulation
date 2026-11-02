# Phase 2.8: results and full algorithm pipeline

Snapshot of 2026-11-01, 11:46, branch `oct_31_general_objects_2_8`. All numbers are measured in simulation (ManiSkill 3, PhysX CPU, xArm7 with gripper). Jobs are still running, so unfinished rows are marked. Results page: https://claude.ai/artifact/QTjhE68M2VAEtU4GG177EQ (private; version 12 predates the kinematic filter results below).

## Update 2026-11-02: second half

The sections below describe the first half. The second half moved to a new benchmark (25 training and 10 untouched test objects, no rolling bodies), a world-model-first planner and a locked evaluation: `docs/cross_object_2_8b/RESULTS.md` is the authoritative report, regenerated from finished runs. Frozen method on test objects: 327/480 (68.1 %, CI 63.8-72.1); on training objects: 858/1200 (71.5 %, CI 68.9-74.0). The 80 % bar is not met.

Changes to the pipeline in section 4: the frozen method is now world model a0 at 75 % plus outcome model p1 at 25 %, with the kinematic filter, turning during travel, least-turn roll and the time cost marked [F]. Fixtures are sets of boxes with yaw, goals can carry a position, both exercised by the generality probes.

## Update 2026-11-01: round cans removed

By the user's decision, tomato soup can and master chef can leave training and evaluation (`docs/cross_object_2_8/EXCLUDED.json`). Bars now read **70 % on 14 training objects, 60 % on unseen objects**. Full-set numbers below stay as recorded.

| Run, start 0 | 14 training objects | 4 unseen objects |
|---|---|---|
| OURS, frozen | 209/336 (62 %, CI 57-67), held 170 | 67/96 (70 %, CI 60-78), held 62 |
| Phase 2.7 hybrid | 141/336 (42 %, CI 37-47), held 111 | 43/96 (45 %, CI 35-55), held 41 |

Dev suite 2 without the tomato can, 84 trials: frozen 38 (45 %), kinematic filter 42 (50 %), all four changes 47 (56 %), simulator ranking 64 (76 %). OURS start 1 so far without cans: 186/312 (60 %), unfinished.

The frozen models s1 and f1 were trained with tomato can data. New models exclude it. The second unseen set contains no can. Cups roll for the same reason and stay in the benchmark.

## 1. Executive verdict

**The direction is promising, and the training bar is not met yet.** On final start 0, OURS reaches 210/360 (58 %, 95 % CI 53-63) on training objects and 72/120 (60 %, CI 51-68) on unseen objects. The bars are 70 % and 60 %. The Phase 2.7 hybrid scores 144/360 (40 %) and 43/120 (36 %) on the same frozen benchmark.

- **Best measured training rate so far:** 170/261 (65 %) on the unfinished final start 1, frozen method. It covers training objects only and is not a final number.
- **Biggest result since the freeze:** on a final-like dev suite, simulator ranking of the same proposals reaches 66/90 (73 %), while learned ranking reaches 47/90 (52 %) with the new kinematic filter. Proposals already suffice for the bar; ranking is the limit.
- **Biggest novelty threat:** contact-mode planners (HiDex, CMGMP) and large point-flow world models (PointWorld) already cover contact-rich planning and geometry-conditioned prediction. What this work adds is held everyday objects as tools, across unseen target objects, learned from play.
- **Main implementation risk:** the outcome model predicts rotation barely better than "the object stays still" (31.5 deg against 31.0 deg). More capacity did not change that.

## 2. Research question

**Hypothesis (falsifiable):** a planner that ranks generic contact primitives with models trained from play on 15 objects reaches at least 70 % success on those objects and at least 60 % on unseen objects, with no object, tool, goal-class or fixture rule. It fails if the unseen rate stays within noise of the Phase 2.7 hybrid.

The broader vision, translating dexterous demonstrations into contact strategies a simple robot can execute, is not tested here.

## 3. Benchmark

| Item | Definition |
|---|---|
| Robot | xArm7 and gripper, 10 Hz control, tool step at most 30 mm per tick, about 19 mm realised |
| Scene | Table, one 15 mm box step, target object beside it |
| Training objects (15) | potted meat can, flat screwdriver, power drill, lego duplo A and E, wood block, cups B, E, J, mustard bottle, nine hole peg test, foam brick, toy airplane C, pudding box, tomato soup can |
| First unseen set (5, used once by OURS and the baseline) | gelatin box, lego duplo C, master chef can, toy airplane E, padlock |
| Second unseen set (5, frozen before any later method change, not used yet) | colored wood blocks, skillet lid, bleach cleanser, cups G, toy airplane D |
| Held tools (8) | apple, sugar box, large marker, fork, tuna can, spoon, medium clamp, phillips screwdriver |
| Goals | yaw 90, yaw 180, alternate stable pose (reorient, tilt 45-135 deg) |
| Success | Geodesic orientation error at most 30 deg for 3 consecutive ticks within 300 control ticks, touching table or step, after robot contact |
| Held | Success, and error still at most 30 deg 12 ticks later |
| Invalid start | Does not settle within 60 ticks, or drifts more than 15 mm or 8 deg before first contact. Reported, replaced by the next frozen start |
| Coverage target | 20 objects × 8 tools × 2 starts × 3 goals = 960 trials |

"Unseen" here means the object never entered play, models, normalisers, tuning or selection. The tools are the same 8 for all objects. Some unseen objects have siblings in training, so they are unseen instances, not always unseen categories.

## 4. Full algorithm pipeline

Status labels: **[F]** part of the frozen method used in the final; **[C]** post-freeze candidate, measured on dev only; **[T]** being tested now.

### 4.1 Overview

```
goal-free play on 15 objects × 8 tools ──► W28-S tick-level world model ─┐
practice: planner proposals labelled in simulation ──► POM outcome model ─┤
                                                                          ▼
measure state ─► propose contacts ─► kinematic filter ─► rank with both models ─► execute closed-loop ─► measure, remember
      ▲                                                                                                       │
      └───────────────────────────────────────────────────────────────────────────────────────────────────────┘
```

### 4.2 Data

| Step | Status | What happens | Volume |
|---|---|---|---|
| Frozen benchmark | F | Objects, stable poses, starts and goals fixed from geometry and a settling test before any play. `scripts/p28_make_split.py`, `scripts/p28_freeze.py` | `docs/cross_object_2_8/SPLIT.json` |
| Goal-free play | F | Random primitives on training objects and tools; each record stores full start and end poses and settles first. `play/collector.py` | w1 360,019 ticks, 8,691 primitives; w2 630,389 ticks, 23,848 primitives |
| Practice | F | Self-sampled starts and goals, never the frozen ones. At each decision every proposal is simulated from the saved state, so one state labels many primitives. `play/practice28.py` | About 50,000 labelled primitives across rounds p1-p4 (rotation-following 26,880, torque-aligned 12,006, library 10,446, rising 1,473) |
| Third play pass | Tested | Play with arm fix and rising pushes, trains world model s2 | No gain, see 6.3 |
| Practice on own states | T | The learned planner drives; every proposal is still labelled in simulation (round p5, 120 pairs) | Running |

### 4.3 Contact primitive [F]

One primitive is a parameter vector θ, in the object's body frame, so it transfers across poses:

`θ = (s, a, v, L, δ, ms, w, φ, leg2, ψ, face)`: contact point s, approach direction a, push direction v, length L, press depth δ, speed ms, wrist rotation (w, φ), optional second leg, roll ψ about the approach axis, tool face.

Execution path: travel to a pre-contact pose (with hull-checked straight travel, otherwise lift over), approach gently through a 25 mm standoff, then the contact leg. A force reflex retreats above 45 N. `play/generic_primitives.py`, `play/candidate_generator.py`.

### 4.4 Proposal generators [F]

All generators read only geometry, the measured pose and the required rotation.

| Generator | Principle | Share |
|---|---|---|
| Rotation-following contact (arc) | The tool follows the rigid arc of the contact point about a feasible pivot: centre-of-mass projection, support points, close fixture points. Contacts can push or drive by friction. Sampling prefers tip contacts when μh > wg. Arcs run past the balance angle. `play/arc.py` | 70 % together with rising pushes |
| Rising push | Straight push on a trailing face, upper part, slope 0-0.35, length 8-16 cm, along the direction a tilt needs. A fixture in that direction acts as the pivot with no special case. Added when tilt error exceeds 15 deg | Interleaved with arcs |
| Torque-aligned push | Pushes whose torque about the centre of mass matches the required rotation | Remainder, 96 sampled, fills to 24 |
| Episodic memory | Stores body-frame contacts that gained at least 8 deg in this episode, re-proposes them scaled by 1, 0.7 or 0.45, forgets them below 3 deg gain | Top 3 |

The Phase 2.7 effect library is off at run time: its candidates were chosen most often and gained 1-7 deg.

### 4.5 Candidate filters and costs

| Step | Status | What it does |
|---|---|---|
| Workspace, table and tool-pose screen | F | Rejects paths that leave the workspace or hit the table |
| Robust IK | F | A failed 30 mm IK step is retried at 0.5, 0.25 and 0.12 of its length, so a command never silently vanishes. Applied to every method |
| Tabu | F | Contacts that changed nothing in this episode are penalised |
| Kinematic filter (`kin`) | C | Walks each tool path through the arm's own IK in controller-sized steps from the current joints. Rejects a step with no solution, a joint jump above 0.6 rad, or a joint within 0.03 rad of a limit. 36 proposals are generated and at most 24 kept; about 63 % pass |
| Turn during travel (`fly_turn`) | C | The tool keeps turning during free travel instead of waiting at a travel waypoint |
| Least-turn roll (`min_turn`) | C | Picks the roll ψ reached with the least turning; the contact point does not change |
| Time cost (`w_time` 0.3) | C | Adds normalised ticks of the path, because the budget is 300 ticks |

### 4.6 Learned models [F]

**W28-S world model** (`models/wm28.py`, `models/train28.py`). Tick-level, ensemble of 7, width 768, point-set geometry of object and tool, fixture relation, no contact tokens as inputs. Trained on 995,869 play ticks. It rolls a primitive's core out from its pre-contact pose.

**POM primitive outcome model** (`models/pom28.py`). One forward pass predicts the outcome of a whole primitive, so nothing compounds. Ensemble of 5, width 512.

- Inputs, in the interaction frame (origin centre of mass, z up, x along the push): 96 object points, 64 tool points at contact, nearest fixture pairs, primitive vector, swept-contact features (first hit, miss, lever arm), height, mass.
- Outputs: probability of motion, rigid motion given motion, arc-follow probability, fixture contact, force.
- Training: motion regressed only on primitives that moved, classification for whether it moves, ranking term over the proposals of one decision state, mirror augmentation.

### 4.7 Scoring [F]

For candidate i and ensemble member m:

```
err[m,i]  = p_moved[m,i] · error(R_predicted[m,i], R_goal) + (1 - p_moved[m,i]) · error_now
cv[i]     = mean of the worst 40 % of members                     (risk-averse)
J_POM[i]  = cv[i]/30 + 0.15·disagreement + force, lost-object, no-progress and tabu terms
J_WM[i]   = risk-averse rollout cost of W28-S + disagreement
J[i]      = 0.5·z(J_POM) + 0.5·z(J_WM)                            (z = zero mean, unit variance over the proposals)
            + 0.3·z(path ticks)                                   [C, w_time]
```

The planner picks the lowest J. Plan time is about 100 ms at 24 candidates, about 190 ms with `kin` and `w_time`.

### 4.8 Execution loop [F]

1. Measure object pose, tool pose and contacts.
2. If error is at most 12 deg, hold.
3. Otherwise continue the running primitive, or end it on done, stall (no progress over 6 ticks), timeout (90 ticks) or infeasibility.
4. On end: record the measured gain, update memory and tabu.
5. Propose, filter, rank, execute the winner in 2-tick steps with closed-loop re-tracking of its waypoints.

Success is measured from the object's state only, never from the chosen primitive.

### 4.9 Frozen configuration

`docs/cross_object_2_8/FROZEN.json`: policy `pom`, world model `results/oplay28/wm/s1`, outcome model `results/oplay28/pom/f1`.

```json
{"candidates": 24, "frac_arc": 0.7, "frac_chain": 0.0, "frac_direct": 0.0, "w_library": 0.0, "w_chain": 0.0, "mem": true, "rising": true, "w_wm": 0.5}
```

Current best post-freeze candidate adds `"fly_turn": true, "min_turn": true, "w_time": 0.3, "kin": true`. It is not frozen.

### 4.10 How general the pipeline is

| Direction | What already holds | What is still specific |
|---|---|---|
| New objects | Only hull, mass and stable geometry are read; 5 unseen objects ran without any change | Object collision in simulation is a convex hull; concave features are not exercised |
| New tools | Tool points and faces are read from geometry | Rigid grasp, one fixed grasp per tool, tool pointing down within about 45 deg |
| New fixtures | Pivots and rising pushes treat a fixture as ordinary contact; no fixture rule in selection | Code and features read one axis-aligned box. Other shapes need a hull set in place of `center` and `half`. Not tested |
| New tasks | Cost is goal rotation only; generators take the required rotation | Position goals are not in the cost. Not tested |
| New robots | Kinematic filter uses the robot's own IK | Models were trained on one arm |

So general in principle for objects, tools, fixtures and goals; measured only for new objects.

## 5. Current evidence: final evaluation

### 5.1 Frozen method against the baseline

| Run | Split | Success | 95 % CI | Held | Yaw 90 | Yaw 180 | Reorient | Invalid | Lost |
|---|---|---|---|---|---|---|---|---|---|
| OURS, start 0 | Training | **210/360 (58 %)** | 53-63 | 170 | 94/120 | 66/120 | 50/120 | 30 | 34 |
| OURS, start 0 | Unseen | **72/120 (60 %)** | 51-68 | 67 | 28/40 | 23/40 | 21/40 | 8 | 15 |
| Phase 2.7 hybrid, start 0 | Training | 144/360 (40 %) | 35-45 | 112 | 72/120 | 39/120 | 33/120 | 51 | 49 |
| Phase 2.7 hybrid, start 0 | Unseen | 43/120 (36 %) | 28-45 | 41 | 18/40 | 10/40 | 15/40 | 15 | 23 |
| OURS, start 1 (unfinished, 87 of 120 training cells) | Training | 170/261 (65 %) | 59-71 | not read | 64/89 | 44/89 | 62/89 | | |
| OURS, start 1 | Unseen | not run | | | | | | | |
| Phase 2.7 hybrid, start 1 | Both | not run | | | | | | | |

Do not pool start 1 until it finishes: `RESULTS.md` prints a pooled partial row, and some replaced start-0 trials repeat start-1 trials. Start 1 has so far finished 12 objects, so its rate may shift. Coverage is 480 of the 960 trials per method, plus the unfinished start 1.

### 5.2 Success by object, start 0, out of 24

| Object | OURS | 2.7 hybrid | Object | OURS | 2.7 hybrid |
|---|---|---|---|---|---|
| power drill | 22 | 8 | foam brick | 15 | 12 |
| nine hole peg test | 22 | 15 | cups B | 15 | 9 |
| flat screwdriver | 19 | 4 | airplane C | 12 | 6 |
| lego E | 17 | 14 | lego A | 13 | 9 |
| wood block | 16 | 8 | pudding box | 11 | 12 |
| mustard bottle | 15 | 15 | cups J | 10 | 7 |
| potted meat can | 15 | 14 | cups E | 7 | 8 |
| tomato soup can | 1 | 3 | | | |
| **Unseen:** gelatin box | 21 | 18 | lego C | 17 | 8 |
| padlock | 15 | 9 | airplane E | 14 | 8 |
| master chef can | 5 | 0 | | | |

### 5.3 Models

| Model | Metric | Result |
|---|---|---|
| W28-S, s1 | Rotation error at 1, 5, 15 steps, all windows | 1.53, 5.27, 13.8 deg; object stays still 2.10, 7.14, 14.78 deg |
| W28-S, s1 | Contact windows | 2.12, 6.96, 14.26 deg; object stays still 2.42, 8.10, 15.70 deg |
| POM p8, 50,591 primitives | Decision regret on held-out objects | 23.0 deg; random choice 31.1 deg |
| POM p8 | Moved accuracy | 0.81 |
| Shadow test, 47 decisions | Regret: learned, random, simulator with 1.5 mm noise | 28.1, 33.2, 8.5 deg |

The shadow test matters: outcomes are predictable from the state, so the gap to simulator ranking is model quality, not chaos.

## 6. Current evidence: dev experiments

Dev suite 1 is 72 trials on 6 training objects with apple and fork. Dev suite 2 is 90 trials: all 15 training objects, 2 tools each by a fixed rotation, start 2. Compare rows within a suite only. Gaps under about 15 points are within noise at these sizes.

### 6.1 Dev suite 1, methods and ablations

| Row | Success | 95 % CI |
|---|---|---|
| Simulator ranking, new contacts (privileged upper bound) | 56/72 (78 %) | 67-86 |
| **OURS, frozen** | **52/72 (72 %)** | 61-81 |
| W28-S ranking, memory | 49/72 (68 %) | 57-78 |
| W28-S ranking | 46/72 (64 %) | 52-74 |
| Outcome model ranking, memory | 45/72 (62 %) | 51-73 |
| OURS with world model s2 | 47/72 (65 %) | 54-75 |
| **Ablation: no rising pushes** | 46/72 (64 %) | 52-74 |
| **Ablation: no memory** | 45/72 (62 %) | 51-73 |
| **Ablation: no arcs** | 42/72 (58 %) | 47-69 |
| W28-S, old proposals | 38/72 (53 %) | 41-64 |
| Phase 2.7 hybrid retrained on 2.8 play | 33/72 (46 %) | 35-57 |
| Phase 2.7 hybrid | 30/72 (42 %) | 31-53 |
| Random choice among new contacts | 20/72 (28 %) | 19-39 |
| Library retrieval only | 19/72 (26 %) | 18-38 |

Ablations of the frozen method use the same outcome model p8 and world model s1 as the OURS row. The dev rate overstated the final rate because this suite left out the hardest objects and tools.

### 6.2 Dev suite 2, post-freeze improvements

| Row | Success | 95 % CI | Yaw 90 | Yaw 180 | Reorient | Lost |
|---|---|---|---|---|---|---|
| Frozen method | 38/90 (42 %) | 33-53 | 13/30 | 10/30 | 15/30 | 14 |
| + turn during travel | 37/90 (41 %) | 32-51 | 10/30 | 11/30 | 16/30 | 11 |
| + least-turn roll | 38/90 (42 %) | 33-53 | 16/30 | 9/30 | 13/30 | 10 |
| + time cost | 41/90 (46 %) | 36-56 | 19/30 | 10/30 | 12/30 | 15 |
| Frozen + kinematic filter | 44/90 (49 %) | 39-59 | 19/30 | 9/30 | 16/30 | 13 |
| **All four** | **47/90 (52 %)** | 42-62 | 21/30 | 11/30 | 15/30 | 9 |
| Simulator ranking + speed fixes | 66/90 (73 %) | 63-81 | 24/30 | 19/30 | 23/30 | 9 |

Individually these gains are within noise; the pattern across rows and the stall reduction below are the evidence. Simulator ranking used about 830 ms per decision and is privileged.

### 6.3 Diagnostics behind these decisions

| Finding | Measurement |
|---|---|
| Time is mostly free-space | Contact about 22 % of ticks on one audited cell; 28 % free-space ticks with no translation while the tool turned or the arm stopped |
| Arm stops before contact | 28-30 % of our chosen primitives stall before reaching the object, about 10 % under simulator ranking; 7-11 % with the kinematic filter |
| Why the arm stops | On two audited cells, most stuck ticks had no object contact; IK failures and joint 7 at its limit are the largest named causes, and part stays unexplained |
| Capacity is not the limit | Width 1024, 30,000 steps: regret 22.8 deg, rotation error 31.5 deg against 31.0 deg for no motion, magnitude correlation about 0.19 |
| Can the network fit | On 6,576 samples for 2,500 steps: training rotation error fell from 24.7 baseline to 19.6, validation stayed at 29.6 against 29.8. It generalises poorly across decision states |
| Rolling objects | Tomato, cups: contacts of 1-7 ticks send them rolling at 10-20 cm/s. Success ignores symmetry, so rolling about the object's own axis counts as orientation error |

## 7. Failures and open questions

### 7.1 Failure types, final start 0, 150 training failures

| Type | Evidence | Status |
|---|---|---|
| Rolling objects | Tomato and three cups make up 63 of the 150 failures | Unsolved. Slow contact did not help |
| Hard reorient goals | Each object has one goal per start, repeated over 8 tools. Six flat objects: 2/48 at start 0, 12/24 on starts 2 and 3 with time fixes on | Earlier "flat objects cannot tilt" was too broad and is corrected |
| Yaw 180 out of time | 54 failures, median best error 83 deg | Partly improved by memory |
| Light irregular objects | Airplane C: 12/24; short hits spin it | Open |
| Tips that pass through the goal | 210 successes, 170 held | Reported as held rate |

### 7.2 Negative results, kept

| Tried | Result |
|---|---|
| Slow contact for bodies that roll easily | 6, 4, 4 of 23; simulator ranking 6 against 3 of 11. Dropped |
| World model s2 on third play pass | 47/72 against 52/72. s1 stays |
| Handwritten yaw, push to step, tip (`tilt_plan`) | Dev 12/24 against 12/24, changes almost no trial. Off, labelled variant |
| Closed-loop arc servo | Oracle 16/24, more lost objects |
| Contact speed 0.12-0.3 | Oracle 13/24 against 27/36 |
| Tilt-weighted error | Oracle 25/36 against 27/36 |
| Depth-2 chaining over the outcome model | 30/54, no gain |
| Library candidates with predicted bonus | 32/72 against 43/72 without |
| 64 candidates | 10/24, no gain |
| Quasi-static contact model as input | Accurate on gentle pushes, no regret gain |
| Tree boosting, listwise ranking loss | Same regret |
| Risk-neutral scoring, stronger memory trust | 38/72 and 40/72 against 42/72 |
| Larger outcome model | Same regret |

### 7.3 Corrections made during the phase

- Early partial data suggested better ranking could not reach 70 %. The full suite shows simulator ranking at 73 %, so that reading was wrong.
- A silent IK freeze predates 2.8. Comparisons before 22:35 on 2026-10-31 understate planners. See `docs/cross_object_2_8/CORRECTIONS_TO_EARLIER_PHASES.md`.
- About 5 hours were lost when the session stopped at 23:58; the machine sat idle from 00:56 to 05:53.

### 7.4 Unresolved

- Why the outcome model generalises so poorly across decision states while simulator outcomes stay predictable.
- Whether success should respect object symmetry. Changing it would change the benchmark, so it needs declaring before a new unseen run.
- About a third of stuck ticks in the audit have no named cause.
- Whether the second unseen set is comparable to the first: two objects exceed the original size or mass limits, so it may be harder.

## 8. Related work

Citations come from the verified surveys in `docs/oct29/related_work.md` and `docs/cross_effector_wm_2_2/RELATED_WORK_CROSS_EMBODIMENT.md`. Overlap and limitation columns are author inference.

| Paper | Year | Method | Overlap | Limitation relative to this work |
|---|---|---|---|---|
| [Hierarchical Contact Exploration (HiDex)](https://arxiv.org/abs/2307.00383) | 2024 | MCTS over object motion, environment and robot contacts | Plans which contact does what | Known model, search per task, no learning across objects |
| [Global Planning via Local Smoothing of Quasi-dynamic Contact Models](https://arxiv.org/abs/2206.10787) | 2023 | Smoothed contact model in a sampling planner | Quasi-static reasoning | Model given; our quasi-static test did not improve ranking |
| [Learning to Grasp the Ungraspable](https://arxiv.org/abs/2211.01500) | 2022 | Model-free RL, pushing against a wall | Environment as pivot, parallel gripper | One task family, no held tools |
| [One-Shot Transfer of Long-Horizon Extrinsic Manipulation](https://arxiv.org/abs/2404.07468) | 2024 | Demonstrated sequence, contact retargeting | Fixture use across objects | Needs a demonstration; we use play |
| [Scaling Cross-Embodiment World Models](https://arxiv.org/abs/2511.01177) | 2025 | Hands as particles, graph world model and MPC | Set-based geometry, MPC | Hands, not held objects as tools |
| [PointWorld](https://arxiv.org/abs/2601.03782) | 2026 | 3D point-flow forecasting, about 2M trajectories | Geometry-conditioned prediction in MPC | Far more data, different task set |
| [XEWorld](https://arxiv.org/abs/2608.05799) | 2026 | Action representations for unseen embodiments | Why numeric actions fail across bodies | Video models, no contact primitive layer |

## 9. Alternative methods

| Approach | Cost | Measured value | Expected value next |
|---|---|---|---|
| Train on the planner's own states (round p5) | Running, about 2 hours | Not measured | **High**: closes the gap between practice states and failure states |
| Contact-local model inputs (points near the swept contact) | About a day | Not run | High if p5 alone is not enough: global pooling blurs the contact |
| Kinematic filter and speed fixes | Built | 38 to 47 of 90 on dev | Keep; freeze with the next model |
| Online adaptation within an episode | About a day | Memory alone gives +7 of 72 | Moderate |
| Simulator as the planner's model | Built | 66/90, privileged | Upper bound and baseline only |
| Yaw, approach and tip subgoals | Built | No effect | Low; off |
| Larger outcome model | Built | No gain | Stop |

## 10. Recommended direction

1. **Primary:** the self-improvement loop. The learned planner runs, the simulator labels all its proposals, the models retrain, and the dev suite decides. Reason: ranking is the limit and the failure states are not in current practice data. Criterion: at least 55/90 (61 %) on dev suite 2, then the final.
2. **If that stalls:** contact-local inputs for the outcome model. Reason: validation does not improve with capacity. Criterion: regret below 18 deg on held-out objects.
3. **Keep:** kinematic filter, turn during travel, least-turn roll, time cost.
4. **Decide before the next unseen run:** how to treat rolling objects and symmetry. Reason: they are the largest failure class and partly a definition of success.

## 11. Decisive experiments

| Experiment | Baseline | Control | Metric | Go / no-go |
|---|---|---|---|---|
| Retrain POM and W28-S with p5 | Current best 47/90 | Same 90 trials | Success, regret | Go if at least 55/90; stop this path if no gain after two rounds |
| Contact-local POM inputs | Same model without them | Same data split | Regret on held-out objects | Go if below 18 deg |
| Frozen v2 on starts 0 and 1, training objects | 210/360 | Same frozen trials | Success | Bar: 70 % |
| Frozen v2 on second unseen set, plus baseline | Phase 2.7 hybrid on same objects | Same trials | Success | Bar: 60 % |

## 12. Action plan

1. Finish round p5, retrain, re-run dev suite 2.
2. Repeat the loop while it gains. Then freeze v2 from dev data only.
3. Run v2 on training starts 0 and 1 and on the second unseen set, with the 2.7 hybrid on the same objects.
4. Finish frozen start 1 for the record; `b0_s1` runs only if slots are free.
5. Update the page with the rows in section 6.2.

Do not build yet: larger candidate pools, deeper chaining over current models, arc servo, more model capacity, or more slow-contact variants. Each was measured without gain.

## 13. Reproduce

```bash
# always through the guard, PYTHONPATH=src, conda env opman (GPU training: opman_gpu)
python -m opportunistic_play.planning.eval28 --asset 036_wood_block --tool ycb:013_apple --policy pom --starts 0 \
  --planner-json "$(python -c 'import json;print(json.dumps(json.load(open("docs/cross_object_2_8/FROZEN.json"))["planner"]))')" \
  --checkpoint results/oplay28/wm/s1 --pom results/oplay28/pom/f1 --out results/oplay28/x
python scripts/p28_dev2.py <name> '<planner json>'            # job file for dev suite 2
python scripts/guard/queue.py jobs/p28_dev2_<name>.txt --parallel 4 --global-prefix p28_fi --min-free-gb 7
python scripts/p28_devsum.py dev2/<name>                      # summary
python scripts/p28_pair.py dev2/a dev2/b                      # paired comparison on shared trials
python -m opportunistic_play.reporting.aggregate28            # page data
python scripts/p28_results.py                                 # RESULTS.md
```

| Path | Content |
|---|---|
| `docs/cross_object_2_8/` | Split, frozen configs, method, generated results, failures, run log, handoff, corrections |
| `results/oplay28/final/` | `ours_s0`, `b0_s0`, `ours_s1` (partial) |
| `results/oplay28/dev/`, `dev2/` | Dev suites 1 and 2 |
| `results/oplay28/wm/`, `pom/` | Models s1, s2, f1, p8, q1 and others |
| `results/oplay28/practice/` | Rounds p1-p5 |
| `results/oplay28/diag/` | Motion and stuck-arm audits |
| `src/opportunistic_play/planning/mpc28.py` | Planner |
| `src/opportunistic_play/planning/eval28.py` | Evaluation |

## 14. Final quality check

1. Research decision in two minutes: sections 1 and 10.
2. Novelty against the closest papers: sections 1 and 8.
3. Next three experiments: section 11.
4. Failures and caveats: section 7, section 5.1 notes.
5. Every recommendation has a reason and a measurable criterion: sections 10 and 11.
