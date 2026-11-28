#!/usr/bin/env bash
# Phase 3.12 Gate C: append the quarter-panel jobs of the given arms (default: the two primary arms) and make sure the evaluation queue runs.
#   bash scripts/v312/launch_gateC.sh [arm ...]      (PAR=8 while a training holds the play pool, 11 otherwise)
set -u
ARMS=${@:-ditmpc312 ditplan312}; PAR=${PAR:-8}
for a in $ARMS; do python3 scripts/v312/mkjobs312.py $a quarter; done
systemctl --user is-active --quiet bdex-q312_eval || scripts/guard/launch.sh q312_eval 1G -- python scripts/guard/queue.py jobs/q312_eval.txt --parallel $PAR --global-prefix p312 --min-free-gb 5
sleep 2; systemctl --user is-active bdex-q312_eval; tail -2 results/logs/q312_eval.log
