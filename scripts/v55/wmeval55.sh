#!/usr/bin/env bash
# Phase 5.5 Route B closed-loop screen: learned-dynamics MPC (mpc55x, full pool, extended-decision protocol) on a panel.
#   bash scripts/v55/wmeval55.sh <model_dir> <tag> <panel: smoke|dev|test> [extra mpc55x args, e.g. --rank-all --record]
set -u; cd "$(dirname "$0")/../.."
m=$1; tag=$2; panel=$3; shift 3
case $panel in smoke) R="100 107"; O=results/phase_5_5/eval/smoke55;; dev) R="200 223"; O=results/phase_5_5/eval/dev55;; test) R="500 595"; O=results/phase_5_5/eval/test55;; esac
set -- $R "$@"; lo=$1; hi=$2; shift 2
bash scripts/v55/q55x.sh reorient,reposition,repose $lo $hi 12 -- --arm wm --pool full --tag $tag --max-decisions 24 --model ens52:$m --log "$@" --out $O
