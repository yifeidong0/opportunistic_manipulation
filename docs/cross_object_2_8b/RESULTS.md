# Phase 2.8, second half: world-model-first manipulation on a clean benchmark

Written for a robotics researcher who has not followed the internal phases. All numbers are measured in simulation (ManiSkill 3, PhysX CPU, xArm7 with a parallel gripper). Results page: https://claude.ai/artifact/QTjhE68M2VAEtU4GG177EQ

## Verdict

**The 80 % bar is not met, and the gap is now well understood.** The frozen method reaches 327/480 (68.1 %) on 10 untouched test objects (95 % interval 63.8-72.1) and 858/1200 (71.5 %) on 25 training objects (68.9-74.0). The Phase 2.7 hybrid on finished test cells reaches 96/480 (20.0 %) (80 of 80 cells).

- **What works:** the method transfers to objects it has never seen, with only about 3 points between training and test objects. It also works unchanged across fixture heights, poses and counts.
- **What limits it:** reorientation (82/160 on test objects), where the object must be tipped, and toppling during yaw on objects standing on a thin edge.
- **Novelty threat:** contact-mode planners and large point-flow world models cover parts of this. What this work adds is a held-object tool, unseen target objects, and learning from play alone. It needs a real-robot test to be a claim beyond simulation.
- **Main risk:** the learned ranker stays well below simulator ranking of the same proposals (privileged upper bound 126/148 (85 %) on training objects in development), and no model change tried so far closed that gap.

## Question

Can a planner that predicts futures with a learned world model, trained from play on 25 non-rolling objects with 8 held tools, reorient objects at 80 % success or better, including objects it has never seen, with no rule that names an object, tool, goal class or fixture? Result: no, not yet.

## Benchmark

25 training objects, 10 test objects never used as targets before, 3 development objects from the first half. Cans, cups, bottles, jars, balls, pots and rods are excluded by geometric tests (roll index, axis index), not by name alone. Sources: YCB and Google Scanned Objects (CC-BY 4.0). Rules were fixed in `PREREGISTRATION.md` before any play. Each tool sees its own starts, 8 tools × 2 starts × 3 goals per object: 1,200 training and 480 test trials. Success: orientation within 30 deg for 3 ticks within 300 control ticks, after robot contact, object supported. Held: still within 30 deg 12 ticks later.

## Method in plain language

The robot holds a tool and looks at the object's pose. It samples about 36 contact proposals (rotation-following arcs, rising pushes, torque-aligned pushes, contacts that worked earlier in this episode), keeps those the arm can reach by walking the path through its own inverse kinematics, and predicts each outcome. The world model rolls the primitive forward tick by tick from the pre-contact pose. A small outcome model predicts the whole primitive's result. The scores are normalised and combined 75 % world model, 25 % outcome model, plus a time cost. The best proposal runs closed-loop, the effect is measured, and the planner repeats.

| Component | Input | Output | Trained on |
|---|---|---|---|
| World model a0 | Object, tool and fixture points, object and tool state, action | Next rigid state, contact activations | 1,000,050 play ticks, 200 object and tool pairs |
| Outcome model p1 | Object, tool and fixture points at contact, primitive parameters | Moved or not, rigid motion, force | 22,008 labelled proposals |
| Simulator | Used only to label training data and as a privileged baseline, never at test time | | |

## Locked evaluation

| Run | Success | 95 % interval | Cells | Held | Yaw 90 | Yaw 180 | Reorient | Lost | Invalid starts |
|---|---|---|---|---|---|---|---|---|---|
| **Ours, test objects** | **327/480 (68.1 %)** | 63.8-72.1 | 80/80 | 315 | 134/160 | 111/160 | 82/160 | 5 | 30 |
| Ours, training objects | 858/1200 (71.5 %) | 68.9-74.0 | 200/200 | 831 | 340/400 | 295/400 | 223/400 | 13 | 69 |
| Phase 2.7 hybrid, test objects | 96/480 (20.0 %) | 16.7-23.8 | 80/80 | 88 | 45/160 | 10/160 | 41/160 | 8 | 31 |
| Phase 2.7 hybrid, training objects | 91/246 (37.0 %) | 31.2-43.2 | 41/200 | 85 | 40/82 | 19/82 | 32/82 | 9 | 27 |

Worst test object: Seagate 1TB Wireless Plus mobile, 25/48. Worst training object: 035 power drill, 24/48. Baseline rows cover finished cells only. Per-object, per-tool and per-goal tables: `FINAL_TABLES.json`.

## Development results

These are development numbers on 150 training-object and 36 development-object trials; a gap under about 10 points is within noise. The frozen method was chosen by a written rule from these runs.

| Method | Training objects | Development objects |
|---|---|---|
| Simulator ranking of the same proposals (privileged) | 126/148 (85 %) | 28/36 (78 %) |
| **Ours, frozen: world model 75 % + outcome model 25 %** | **109/150 (73 %)** | **21/36 (58 %)** |
| World model only | 106/150 (71 %) | 23/36 (64 %) |
| Hybrid + follow-through | 109/150 (73 %) | 21/36 (58 %) |
| Hybrid + ensemble sampling when stuck | 109/150 (73 %) | 22/36 (61 %) |
| Newest models (on-policy data) | 108/150 (72 %) | 20/36 (56 %) |
| Hybrid with stretched-object world model | 107/150 (71 %) | 21/36 (58 %) |
| Hybrid with finer-geometry world model | 111/150 (74 %) | 23/36 (64 %) |
| Learned combiner | 101/150 (67 %) | 20/36 (56 %) |
| Hybrid + larger rising-push share | 99/150 (66 %) | 18/36 (50 %) |
| Old hybrid, old models | 104/149 (70 %) | 23/36 (64 %) |
| Random proposal choice | 54/150 (36 %) | 14/36 (39 %) |

## World-model ablation ladder

Mean rotation error on moving windows, 15 ticks ahead, free-running. No motion: 27.21 deg on training windows, 34.35 deg on unseen objects.

| World model | Training windows | Unseen objects | Decision regret (deg) |
|---|---|---|---|
| a0, baseline | 17.21 | 27.13 | 14.4 |
| a1, contact-local inputs | 17.29 | 27.22 | 15.8 |
| a2, + contact-mode heads | 17.34 | 26.77 | 15.8 |
| a3, + 30-tick training | 17.88 | 27.81 | 16.8 |
| b0, + labelled practice trajectories | 17.41 | 27.8 | 14.1 |
| c0, support-change windows weighted 20 times | 19.21 | 26.06 | 15.4 |
| b1, + on-policy trajectories | 16.53 | 28.12 | None |
| e0, + stretched training objects | 15.21 | 26.74 | None |
| g0, finer geometry (192 object points, 128 tool points, 32 contact pairs) on a0's data | 16.14 | 26.59 | 14.8 |

Training-window columns from b0 to e0 include other data, so they are not directly comparable with a0; g0 uses a0's data. Random choice has regret 26.9 deg on the same labelled states. Added inputs and heads did not earn their place. Finer geometry is the only change that improved prediction on unseen objects at the same data and budget (contact windows 14.29 against 14.97 deg), but it did not improve regret or closed-loop success.

Large one-goal comparisons on training objects (paired trials, enough to see about 5 points):

| Reorient, paired | Trials | Success |
|---|---|---|
| Simulator ranking (privileged) | 165 | 126 (76 %) |
| Ours, frozen | 165 | 98 (59 %) |

## Generality probes

Frozen method, unchanged, 6 objects, 2 tools. Labelled apart from the headline.

| Scene | Success |
|---|---|
| standard 15 mm step | 44/68 (65 %) |
| 8 mm step | 47/68 (69 %) |
| 30 mm step | 44/68 (65 %) |
| step moved | 44/68 (65 %) |
| step rotated 30 deg | 48/68 (71 %) |
| no fixture | 49/69 (71 %) |
| two fixtures | 44/66 (67 %) |
| object starts behind the step | 44/70 (63 %) |
| yaw 90 plus an 8 cm position goal | 16/24 (67 %) |
| tool outside the eight (adjustable wrench) | 21/35 (60 %) |

## Failures

| Failure | Evidence | Status |
|---|---|---|
| Reorient: the tip never starts | In 26 of 28 failed dev trials the tilt error never gets under 30 deg | Open. Only 10 % of tilt states have a proposal that reaches the goal in one primitive, against 47 % for yaw |
| Model misses big tilts | 3.8 % of tilt proposals gain over 40 deg; on those the median predicted gain is 9.5 deg | Open |
| Toppling during yaw | 47 of 61 yaw 180 failures on training objects end tilted over; mean peak tilt 77 deg against 10 in successes | Partly avoidable: simulator ranking still topples about 10 % of yaw trials |
| Hard objects | Thin objects standing on an edge, heavy flat packages | Physical limit of a single contact from above |

**Tried without gain, kept on record:** contact-local inputs, contact-mode heads, 30-tick rollout training, soft motion gate, practice and on-policy data, longer training, risk-mode changes, slow contact, scoring after settling, follow-through, ensemble sampling, learned combiner in closed loop, larger rising-push share, physics ordering of tilt proposals, early abort, keep-support filter. Offline gains from the combiner (regret 19.1 against 21.6 deg on held-out objects) did not survive in closed loop.

## Next experiments

1. **Reorient as a sequence.** Train a value of "can this state still reach the goal", from hindsight relabelling of play, so the planner can prefer states from which a tip is possible. Go if reorient exceeds 60 % on 200 paired trials.
2. **Larger, tilt-rich data.** The model has seen only 2.7 % support-change ticks. Go if tilt recall doubles without losing precision.
3. **Goal metric with symmetry and mass sensitivity.** Add the disclosed symmetry-aware metric and a mass sensitivity run, because the benchmark density is an estimate.

Do not build yet: more input features, more proposals, deeper planning over the current models. Each was measured without gain.

## Limits

Simulation only. Collision is the convex hull. Mass is 300 kg/m3 of hull volume. Friction 0.6 is an estimate. Rolling bodies are excluded rather than modelled. The first test set is now spent; a second untouched set is declared in `SPLIT_V2B.json`.

## Final delivery checklist

1. Method and main result in two minutes: Verdict and Method.
2. Novelty and limits: Verdict and Limits.
3. Results map to trial records with correct denominators: `FINAL_TABLES.json`, `results/oplay28b/final/`.
4. Failures visible: Failures.
5. Code tested and reproducible: `tests/test_v2.py`, frozen commit in `FROZEN_V2.json`, worktree `om_locked_v2`.
6. Videos match the evaluated method: `qualitative_manifest.json`, `scripts/v2/check_mosaic.py`.
7. Next experiments by information value: Next experiments.
8. Handoff: this file and `docs/cross_object_2_8/RUN_LOG.md`.
