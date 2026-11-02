# Phase 2.9 results (live)

Updated 2026-11-03 00:42 CET. Status: data collection running, no closed-loop evaluation of the new method yet. Numbers below are partial and verified from files on disk. Elapsed 1.0 h of 12 h. Nothing changed in the method since the previous update; the decision test below is new.

## Question

Can interaction in diverse passive fixture scenes let a robot with a held tool reorient unseen objects, with no scripted solution? Primary bar: above 80 % on the 21 training and 15 test objects of Phase 2.8 (807/1008 and 577/720).

## Method so far

| Component | Now | Against Phase 2.8 |
|---|---|---|
| Scenes | 0-3 passive boxes, continuous size and pose, `envs/scenes29.py` | One 15 mm step |
| Interaction data | At each decision 8 proposals simulated from one saved state, the object continues from one outcome, `play/play29.py` | Goal-free play plus 18,774 labelled proposals |
| Labels | Pose at primitive end and after the tool leaves and the object settles | Primitive end |
| Outcome model | Stay or tip heads, tip probability, any number of boxes, `models/om29.py`, not trained yet | One rotation head, one box |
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

## Results

No new method evaluated yet. Reference: Phase 2.8 test 501/720, training 757/1008. Reflex change alone on the development suite: 120/158 against 116/158.
