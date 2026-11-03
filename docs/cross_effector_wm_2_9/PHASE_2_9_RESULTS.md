# Phase 2.9 results (live)

Updated 2026-11-03 03:50 CET. Status: data round f2 (0-3 fixtures) running, world model w2 retraining on all data so far, two planner variants on the development suite. Elapsed 4.1 h of 12 h. All numbers from files on disk, development data only; no test object has been run. Live page: https://claude.ai/artifact/T8imnudU74FsyyXvoWq1PR. Changed this hour: machine rebooted cleanly at 02:55 and every queue resumed from disk; development runs s1, s2, m1, m2 finished or stopped; videos of the data and of world-model prediction against the simulator are on the page.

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

## Data so far

See `COVERAGE.json` when written. First round, single fixture: about 11 % of labelled proposals tip (settled tilt above 25 deg).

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

Development suite, paired with the Phase 2.8 hybrid on the same trials (base 117/161). Records `results/oplay29/dev/<run>`, summary `scripts/v2/devsum29.py`.

| Run | Change | Paired | Base | Wins / losses | Reorient | State |
|---|---|---|---|---|---|---|
| rm | Phase 2.8 models, median force reflex | 121/161 | 117/161 | 10 / 6 | 33/53 | final |
| m1 | rm + retry of a contact that gained and fell back | 123/161 | 117/161 | 13 / 7 | 35/53 | final, best so far, not significant |
| m2 | m1 + arc servo + follow-through | 35/54 | 41/54 | 3 / 9 | 9/18 | stopped, worse, 9 safety stops |
| s1 | goal head (o1) + world model w1, scoring 75/25 by goal geometry | 110/157 | 113/157 | 14 / 17 | 27/49 | final, no gain |
| s2 | as s1 with the Phase 2.8 world model | 111/157 | 114/157 | 8 / 11 | 29/49 | final, no gain |
| q0 | goal head alone, early model | 89/148 | 110/148 | 10 / 31 | 25/47 | final, worse |
| m3 | m1 + fixture affordances in the pool (20 %) | | | | | running |
| m4 | m1 + wait for the object to rest before deciding | | | | | queued |

World model against the simulator on development objects (video on the page, 16 clips, 4 per outcome): final rotation error 12 deg when the object stayed, 17 deg when it fell back, 67-69 deg when it tipped. A table over all saved rollouts is being computed (`WM_ERROR.json`).

Next: finish f2, retrain the outcome model on all data, test the best scorer with retry; freeze by about 07:15; then Panels A, B, C.
