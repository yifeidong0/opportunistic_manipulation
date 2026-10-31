#!/usr/bin/env bash
# Phase 2.6 chain: after the 2.5 evaluation finishes (W40 + L40 exist), generate and run the grasp-variant cells
cd "$(dirname "$0")/.."
until ! systemctl --user is-active --quiet bdex-p25_chain; do sleep 300; done
[ -f results/oplay25/wm/w40/metrics.json ] || { echo "W40 missing"; exit 1; }
python scripts/p26_make_jobs.py
exec python scripts/guard/queue.py jobs/p26_eval.txt --parallel 3 --global-prefix p26_var --min-free-gb 8
