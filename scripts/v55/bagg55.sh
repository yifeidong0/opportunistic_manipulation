#!/usr/bin/env bash
# Phase 5.5 Route B dynamics aggregation (PLAN_55 §8.6): the learned MPC runs on TRAINING roots (extended-decision protocol, full pool); at every
# decision it visits, every candidate is simulated from the same snapshot (--rank-all) and stored as play-format branch episodes
# (--branch-out) plus decision groups (--record) for the next training round. Learner success on these roots is not a reported result.
#   bash scripts/v55/bagg55.sh <model_dir> <round> <task> <lo> <hi>
set -u; cd "$(dirname "$0")/../.."
m=$1; rd=$2; task=$3; lo=$4; hi=$5
bash scripts/v55/q55x.sh $task $lo $hi 6 -- --arm wm --pool full --max-decisions 24 --model ens52:$m --rank-all --record --log --tag Bagg$rd --out results/phase_5_5/data/bagg --branch-out results/phase_5_5/data/branches/Bagg${rd}_@TASK@
