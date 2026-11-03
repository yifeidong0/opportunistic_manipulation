# Phase 2.9 results (live)

Updated 2026-11-03 02:40 CET. Status: data round 2 running, closed-loop hybrids running. Elapsed 3.0 h of 12 h. All numbers partial, from files on disk, development data only. Changed this hour: failure analysis by tipping ratio (see `PHASE_2_9_FAILURES.md`), play now aims at neighbouring stable poses with the planner's proposals, goal head takes a physics-derived lever input. One bug cost time: a config not restored on model load crashed a batch of runs; fixed, rerun.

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

No new method beats the reference on the development suite yet. Closed loop, paired against the Phase 2.8 hybrid: outcome model with early goal head alone 89/148 against 110/148; 75 % goal head, 25 % world model 58/80 against 63/80. Reference: Phase 2.8 test 501/720, training 757/1008. Reflex change alone on the development suite: 120/158 against 116/158.
