# Phase 2.9 results (live)

Updated 2026-11-03 00:25 CET. Status: data collection running, no evaluation yet. Numbers below are partial and verified from files on disk. Elapsed 0.7 h of 12 h.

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

## Results

No method evaluated yet. Reference: Phase 2.8 test 501/720, training 757/1008. Reflex change alone on the development suite: 120/158 against 116/158.
