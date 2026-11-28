#!/usr/bin/env bash
# Phase 5.5 policy evaluation on Smoke55 (roots 100-107) then Dev55 (200-223), all three tasks: bash scripts/v55/dpeval55.sh <policy.pt> <tag> [smoke|dev|both] [extra dprun55 args]
set -u; cd "$(dirname "$0")/../.."
pol=$1; tag=$2; which=${3:-both}; shift 3 || shift $#
if [ "$which" != "dev" ]; then bash scripts/v55/dpq55.sh $pol $tag results/phase_5_5/eval/smoke55 "reorient:100-107 reposition:100-107 repose:100-107" "$@"; fi
if [ "$which" != "smoke" ]; then bash scripts/v55/dpq55.sh $pol $tag results/phase_5_5/eval/dev55 "reorient:200-223 reposition:200-223 repose:200-223" "$@"; fi
