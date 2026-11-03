# Phase 2.9 results (live)

Updated 2026-11-03 06:25 CET. Elapsed 6.7 h of 12 h. Status: all play data collected; world model wf (tip-weighted, all data) fine-tuning; the Phase 2.8 controller running on the fixture-scene panels B and C from the locked worktree `../om_locked_29` (commit 6ec4945); development run m1w3. No 2.9 test-object result exists yet; results of the 2.8 controller on new scenes are not inspected before the 2.9 freeze. Missed hourly updates at 04:50 and 05:50 are folded in here: data rounds f2, g, u1 finished; 64 jobs lost to a full GPU and rerun or dropped (DECISIONS 15); world-model accuracy measured.

## Question

Can interaction in diverse passive fixture scenes let a robot with a held tool reorient unseen objects, with no scripted solution? Primary bar: above 80 % on the 21 training and 15 test objects of Phase 2.8 (807/1008 and 577/720).

## Method so far

| Component | Now | Against Phase 2.8 |
|---|---|---|
| Scenes | 0-3 passive boxes, continuous size and pose, `envs/scenes29.py` | One 15 mm step |
| Interaction data | At each decision 8 proposals simulated from one saved state, the object continues from one outcome, `play/play29.py` | Goal-free play plus 18,774 labelled proposals |
| Labels | Pose at primitive end and after the tool leaves and the object settles | Primitive end |
| Outcome model | Stay or tip heads, tip probability, any number of boxes, plus a goal head that scores a proposal for a required rotation, trained on hindsight goals, `models/om29.py` | One rotation head, one box |
| Planner | Fixture affordances in the pool, cheap outcome filter, second stage over the outcome model, `planning/mpc29.py`, not tuned yet | 24 one-stage candidates |
| Execution | Force reflex on a 3-tick median | Reflex on each tick |

## Data

| Round | Scenes | Selection | Ticks | Labelled proposals | Tips (settled tilt above 25 deg) |
|---|---|---|---|---|---|
| f1 | 1 random fixture | active | 944,724 | 21,039 | 1,913 |
| c1 | Phase 2.8 step | active | 1,161,716 | 26,014 | 3,048 |
| f2 | 0-3 random fixtures | active | 984,977 | 21,965 | 1,938 |
| g | 0-3 fixtures, stretched training objects, 8 more tools | active | 471,194 | 10,008 | 1,038 |
| u1 | 0-3 fixtures | uniform (control) | 381,717 | 9,055 | 649 |
| total | | | 3,944,328 | 88,081 | 8,586 |

Phase 2.8 had 840,039 play ticks and 18,774 labelled proposals. Development objects (dv, dc, d2) were collected separately for tests and never used in training. Coverage details: `COVERAGE.json`.

## World-model accuracy

Free-running prediction from the first logged state under the logged actions, 2,320 rollouts on the 3 development objects no model trained on, 100 scenes, split by what really happened. Mean rotation error (deg) / centre-of-mass error (cm). `WM_ERROR_free.json`, `WM_ERROR_free_w3.json`, script `scripts/v2/wm_err29.py`.

| Model | Stayed, 10 ticks (n=1835) | Stayed, 30 ticks (n=870) | Fell back, 30 ticks (n=140) | Tipped, 10 ticks (n=192) | Tipped, 30 ticks (n=105) |
|---|---|---|---|---|---|
| No motion | 10.9 / 1.46 | 11.5 / 1.72 | 22.9 / 2.14 | 49.8 / 2.73 | 69.5 / 4.34 |
| a (Phase 2.8) | 7.5 / 0.75 | 11.7 / 1.62 | 21.3 / 1.91 | 39.9 / 1.49 | 53.1 / 2.63 |
| w1 (+ round f1) | 7.8 / 0.73 | 11.0 / 1.43 | 20.7 / 1.80 | 40.6 / 1.47 | 54.8 / 2.55 |
| w2 (+ f1, c1) | 7.6 / 0.70 | 10.6 / 1.33 | 20.4 / 1.77 | 41.0 / 1.46 | 55.8 / 2.53 |
| w3 (+ f1, c1, tips weighted 10x, 30-tick rollouts) | 8.9 / 0.77 | 13.0 / 1.46 | 21.9 / 1.78 | 33.6 / 1.38 | 44.6 / 2.49 |

Reading: after 10 ticks every model clearly beats no motion; by 30 ticks only position stays better, rotation of objects that do not tip is no better than no motion, and at 60 ticks slightly worse. More data (w1, w2) helps position a little and rotation hardly. Weighting tips (w3) cuts tip error by 11 deg at 30 ticks but over-predicts motion when the object stays (13.0 against 10.6), as event weighting did in Phase 2.8. Forcing the tool to its logged pose (diagnostic, 83 rollouts so far) lowers rotation error at 30 ticks from 12.0 to 10.2 deg: tool drift is a minor share; most error is the object's own contact dynamics.

Next model: wf = w3 fine-tuned on all data (2,500 more steps, tip weight 4 instead of 10), to keep the tip gain and lose less on objects that stay.

## Decision test on frozen candidate sets

Proposals simulated from one saved state, on the 3 development objects no model trained on (`results/oplay29/play/dv`, 200 states, script `scripts/v2/regret29.py`). Every predictor ranks the same set of 6-8 proposals. Goals: the sampling intention and poses proposals really reached. Reach = the top pick ends within 30 deg, among states where some proposal does.

| Predictor | Tilt goals: reach | Regret deg | Yaw goals: reach | Regret deg |
|---|---|---|---|---|
| Simulator (best in set) | 99/99 | 0 | 161/161 | 0 |
| Phase 2.8 outcome model | 44/99 | 26.9 | 138/161 | 14.0 |
| Phase 2.8 world model | 15/49 (fewer sets, trajectories saved for contact rollouts only) | 30.8 | 55/63 | 12.8 |
| Random | 30/99 | 34.4 | 118/161 | 22.2 |

The Phase 2.8 world model is no better than random at choosing a tilt in this test. That is the target of the new data.

Goal head trained on the first 8,756 labelled proposals (`results/oplay29/om/oq`), 300 states of the same test: tilt reach 68/129 against Phase 2.8 outcome model 57/129 and random 40/129; yaw reach 197/237 against 200/237 and 181/237. The stay-or-tip heads alone reach 51/129. They predict that a tip happens well (precision 58 % at the base-rate cut, base rate 11 %) and its direction poorly (56 deg error, no-prediction 67 deg), which is why the goal head exists: the goal selects the mode.

Closed loop disagrees so far. Development suite, outcome model with goal head, no world model: 89/148 paired against 110/148 for the Phase 2.8 hybrid, yaw 180 worst at 23/50. That head was trained on goals near reached poses, so it cannot rank progress toward a far goal. A version with far goals is training; hybrids with the world model are running.

## Oracle gap on real planner decisions

Phase 2.8 hybrid with every proposal also simulated, reorient goals on the development suite, 54 trials (`scripts/v2/shadow29.py`, partial while running). In failed trials with tipping ratio 1.2-2, 15 of 95 decisions had a proposal ending at the goal, and the outcome model's pick hit 1 of those 15; a random pick would hit about 5 %. Where the ratio is above 2, 48 of 61 decisions in successful trials had one, and the pick hit 31. So the marginal band is a needle problem: a viable proposal exists, one in twenty proposals, and ranking misses it.

Proposal hit rates per tilt proposal, planner distribution, 3,392 proposals: ratio below 1.2 0.8 %, 1.2-2 3.3 %, above 2 15 %.

## Results

Development suite, paired with the Phase 2.8 hybrid on the same trials (base 117/161). Records `results/oplay29/dev/<run>`, summary `scripts/v2/devsum29.py`. Variants after m1 are also compared with m1 on its trials.

| Run | Change | Paired | Base | Wins / losses | Reorient | State |
|---|---|---|---|---|---|---|
| rm | Phase 2.8 models, median force reflex | 121/161 | 117/161 | 10 / 6 | 33/53 | final |
| m1 | rm + retry of a contact that gained and fell back | 123/161 | 117/161 | 13 / 7 | 35/53 | final, best so far, not significant |
| m2 | m1 + arc servo + follow-through | 35/54 | 41/54 | 3 / 9 | 9/18 | stopped, worse, 9 safety stops |
| m3 | m1 + fixture affordances in the pool (20 %) | 106/146 | m1: 110/146 | 11 / 15 | 26/46 | final, worse than m1 |
| m4 | m1 + wait for rest before deciding | 89/123 | m1: 93/123 | 4 / 8 | 27/41 | stopped (13 cells lost to the GPU incident not rerun), worse than m1 |
| s1 | goal head (o1) + world model w1, scoring 75/25 by goal geometry | 110/157 | 113/157 | 14 / 17 | 27/49 | final, no gain |
| s2 | as s1 with the Phase 2.8 world model | 111/157 | 114/157 | 8 / 11 | 29/49 | final, no gain |
| q0 | goal head alone, early model | 89/148 | 110/148 | 10 / 31 | 25/47 | final, worse |
| m1w3 | m1 with world model w3 | | | | | running |

Plan to the end: freeze at about 07:30 the better of m1 with the Phase 2.8 world model and m1 with wf; Panel A (288 cells), Panels B and C from the locked worktree, paired with the Phase 2.8 controller (already running on B and C: test objects, training objects start 0 only, all of C; subset declared before any result); ablations as time allows; tables, page, report by 11:43.
