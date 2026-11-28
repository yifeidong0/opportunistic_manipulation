#!/usr/bin/env bash
# Dev55 policy evaluation split over 3 units (one per task): bash scripts/v55/devpol55.sh <policy.pt> <tag>
set -u; cd "$(dirname "$0")/../.."
for t in reorient reposition repose; do bash scripts/guard/launch.sh p55_dev_${2}_$t 3G -- bash scripts/v55/dpq55.sh $1 $2 results/phase_5_5/eval/dev55 "$t:200-223"; done
