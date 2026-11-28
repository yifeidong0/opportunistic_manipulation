#!/usr/bin/env bash
# Phase 5.5 second collection wave with the selected teacher (T1 flags in mpc55x): bash scripts/v55/coll2_55.sh <task> <tag> "<teacher flags>"
#   roots 1200-1239: labeled sub-optimal perturbation at a random decision 0-2 (recovery continuations, D_recovery)
#   roots 1100-1159: ordinary teacher trials (D_demo / D_cf)
# All with --record --log and a branch store per task and tag. Resumable (finished roots skipped).
set -u; cd "$(dirname "$0")/../.."
task=$1; tag=$2; fl=$3
bash scripts/v55/q55x.sh $task 1200 1239 8 -- --arm sim --pool full --tag ${tag}rec $fl --recover-at rand --record --log --out results/phase_5_5/data/t1 --branch-out results/phase_5_5/data/branches/${tag}rec_@TASK@
bash scripts/v55/q55x.sh $task 1100 1159 8 -- --arm sim --pool full --tag $tag $fl --record --log --out results/phase_5_5/data/t1 --branch-out results/phase_5_5/data/branches/${tag}_@TASK@
