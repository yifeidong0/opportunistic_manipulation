#!/usr/bin/env bash
# Phase 2.5 pipeline chain: wait for the G6 play pass -> build job files -> train W40 (GPU) -> evaluation cells (parallel 4)
cd "$(dirname "$0")/.."
until ! systemctl --user is-active --quiet bdex-p25_queue_play; do sleep 180; done
python scripts/p25_make_jobs.py
python scripts/guard/queue.py jobs/p25_wm.txt --parallel 1 --global-prefix p25_wm --min-free-gb 8
until [ -f results/oplay25/wm/w40/metrics.json ]; do sleep 120; if ! systemctl --user is-active --quiet bdex-p25_wm_w40 && ! systemctl --user is-active --quiet bdex-p25_queue_wm_inner; then [ -f results/oplay25/wm/w40/metrics.json ] || { echo "W40 training did not finish"; exit 1; }; fi; done
exec python scripts/guard/queue.py jobs/p25_eval.txt --parallel 5 --global-prefix p25_ev --min-free-gb 8
