#!/usr/bin/env bash
# Phase 5.7 item 4 smoke: privileged planner (simulator ranking) with the Ours 5.6 settings on one tool-object system, one root per task
# (reorient 200, reposition 201, repose 202) -> results/phase_5_7/geo_smoke/<combo>/<task>/sim. Resumable (finished roots are skipped).
#   bash scripts/v57/geosmoke57.sh <combo> <system> <grasp>     e.g. bash scripts/v57/geosmoke57.sh c_FB_phillips FB 043_phillips_screwdriver:g0
# Run it through the guard: bash scripts/guard/launch.sh p57_geo_<combo> 5G --env opman -- bash scripts/v57/geosmoke57.sh ...
set -u; cd "$(dirname "$0")/../.."
combo=$1; sys=$2; grasp=$3; TR=${4:-"reorient:200 reposition:201 repose:202"}; A=docs/cross_effector_wm_5_7/ASSETS_57.json   # optional 4th arg: "task:root ..." (face-change extra: "reorient:201 repose:203")
ARGS="--arm sim --pool full --max-decisions 24 --kin-check --refine-multi --sel-cost hinge --pool-mult 2 --stop-rot 12 --stop-pos 2.4 --log --system $sys --assets $A --grasp $grasp --tag sim --out results/phase_5_7/geo_smoke/$combo"
for tr in $TR; do
  bash scripts/v57/q57s.sh ${tr%%:*} ${tr##*:} -- $ARGS
done
echo "$(date +%H:%M:%S) GEOSMOKE57_DONE $combo"
