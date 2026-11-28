#!/usr/bin/env bash
# Policy evaluation for ONE task: Smoke55 (100-107) then Dev55 (200-223). bash scripts/v55/dpevaltask55.sh <policy.pt> <tag> <task> [extra dprun55 args]
set -u; cd "$(dirname "$0")/../.."
pol=$1; tag=$2; task=$3; shift 3
bash scripts/v55/dpq55.sh $pol $tag results/phase_5_5/eval/smoke55 "$task:100-107" "$@"
bash scripts/v55/dpq55.sh $pol $tag results/phase_5_5/eval/dev55 "$task:200-223" "$@"
