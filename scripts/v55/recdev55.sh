#!/usr/bin/env bash
# RecoveryDev55 generation (PLAN_55 §4): T0 with a labeled sub-optimal, non-lost candidate executed at decision 1 on roots 400-423
# (reorient 400-407, reposition 408-415, repose 416-423), --record. The decision-2 snapshot (state after the perturbed primitive) is the disturbed
# start state; scripts/v55/mkstarts55.py turns it into continuation start files for every controller. The teacher's own continuation = T0 recovery reference.
set -u; cd "$(dirname "$0")/../.."
bash scripts/v55/q55.sh reorient 400 407 8 -- --arm sim --pool full --tag T0rec1 --recover-at 1 --record --log --out results/phase_5_5/eval/recdev55
bash scripts/v55/q55.sh reposition 408 415 8 -- --arm sim --pool full --tag T0rec1 --recover-at 1 --record --log --out results/phase_5_5/eval/recdev55
bash scripts/v55/q55.sh repose 416 423 8 -- --arm sim --pool full --tag T0rec1 --recover-at 1 --record --log --out results/phase_5_5/eval/recdev55
